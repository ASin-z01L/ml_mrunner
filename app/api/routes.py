from pathlib import Path
import uuid
import logging
from fastapi import APIRouter, UploadFile, status
from fastapi.responses import JSONResponse
from app.dependencies import Settings, QueueLength
from app.tasks import predict as task_predict

router = APIRouter()


@router.post('/predict')
async def predict(
        file: UploadFile,
        conf: Settings,
        queue_length: QueueLength):
    if queue_length == -1:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                'status': 'ERROR',
                'detail': 'The service is temporarily unavailable'
            }
        )

    if queue_length + 1 > conf.queue_length:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                'status': 'ERROR',
                'detail': 'Try again later, once the queue has cleared'
            }
        )

    task_id = str(uuid.uuid4())
    file_name = f'{task_id}.csv'
    file_path = Path(conf.base_dir) / 'data' / 'in' / file_name

    try:
        with open(file_path, 'wb') as f:
            while chunk := await file.read(1024 * 1024):
                f.write(chunk)

        task_predict.apply_async(args=[conf.model_path, file_path.as_posix(), conf.problem_type], task_id=task_id)

        return {
            'status': 'PENDING',
            'task_id': task_id,
        }

    except (ValueError, RuntimeError, AttributeError, OSError) as e:
        logging.error(str(e))

        try:
            file_path.unlink()
        except OSError:
            logging.warning(f"Failed to delete {file_path}")

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                'status': 'ERROR',
                'task_id': task_id,
                'detail': str(e)
            }
        )
