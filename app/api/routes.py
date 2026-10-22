from fastapi import APIRouter

router = APIRouter()


@router.post('/predict')
async def predict():
    ...


@router.get('/result/{job_id}')
async def result(job_id: str):
    ...
