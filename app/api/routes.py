import uuid
import logging
from fastapi import APIRouter, UploadFile, status
from fastapi.responses import JSONResponse, StreamingResponse
from celery.result import AsyncResult
from redis.exceptions import ConnectionError as RedisConnectionError
from app.dependencies import Settings, QueueLength, CeleryApp, SatelliteAlive, ValidateCSVFile
from app.utils.csv_io import file_read_stream
from app.tasks import predict_task

router = APIRouter()


@router.post('/predict')
async def predict(
        file: UploadFile,
        conf: Settings,
        csv_valid: ValidateCSVFile,
        queue_length: QueueLength,
        satellite_alive: SatelliteAlive):
    if not csv_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                'status': 'ERROR',
                'detail': f'Invalid CSV: {file.filename!r}'
            }
        )

    if queue_length == -1 or not satellite_alive:
        reason = 'Redis' if queue_length == -1 else 'Celery workers'
        logging.critical(f'Service dependency unavailable: {reason}')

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
    file_in_path = conf.data_in_dir / file_name

    try:
        with open(file_in_path, 'wb') as f:
            while chunk := await file.read(1024 * 1024):
                f.write(chunk)

        predict_task.apply_async(args=[task_id, file_in_path.as_posix()], task_id=task_id)

        return {
            'status': 'PENDING',
            'task_id': task_id,
        }

    except (ValueError, RuntimeError, OSError) as e:
        logging.error(str(e))

        try:
            file_in_path.unlink()
        except OSError:
            logging.warning(f"Failed to delete {file_in_path}")

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                'status': 'ERROR',
                'task_id': task_id,
                'detail': str(e)
            }
        )


@router.get('/result_status/{task_id}')
def result_status(task_id: str,
                  celery_app: CeleryApp):
    try:
        res = AsyncResult(task_id, app=celery_app)

        if res.failed():
            error_string = f'{type(res.result).__name__}: {str(res.result)}'
            logging.error(error_string)

            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    'status': 'ERROR',
                    'task_id': task_id,
                    'detail': error_string
                }
            )

        return {
            'status': res.status,
            'task_id': task_id,
        }
    except (ConnectionError, RedisConnectionError) as e:
        logging.critical(str(e))

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                'status': 'ERROR',
                'detail': 'The service is temporarily unavailable'
            }
        )


@router.get('/result_download/{task_id}')
async def result_download(
        task_id: str,
        conf: Settings):
    file_name = f'{task_id}.csv'
    file_out_path = conf.data_out_dir / file_name

    if not file_out_path.exists():
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                'status': 'ERROR',
                'task_id': task_id,
                'detail': f'The result file for the task {task_id!r} was not found'
            }
        )

    file_in_path = conf.data_in_dir / file_name

    try:
        file_in_path.unlink()
    except OSError:
        logging.warning(f"Failed to delete {file_in_path}")

    return StreamingResponse(
        file_read_stream(file_out_path.as_posix()),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{file_name}"'
        }
    )


@router.get('/health')
def health():
    return {'status': 'ok'}
