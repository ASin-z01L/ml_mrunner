import csv
import aiofiles
from typing import Iterator, Any, AsyncGenerator
from app.core.schemas.io import PredictionResult


def read_batches(file_path: str, batch_size: int = 1000) -> Iterator[list[dict]]:
    """
    Reading a batch from a CSV file

    :param file_path: str
    :param batch_size: int
    :return: Iterator[list[dict]], batch from file
    """
    with open(file_path, 'r') as file:
        reader = csv.DictReader(file)
        batch = []

        for row in reader:
            batch.append(row)

            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch


def write_batches(batch: list[PredictionResult], file_path: str) -> None:
    """
    Writing a batch to a CSV file

    :param batch: list[PredictionResult]
    :param file_path: str
    :return: None
    """
    with open(file_path, 'a') as file:
        writer = csv.DictWriter(file, fieldnames=['prediction'])

        for item in batch:
            writer.writerow({"prediction": item.prediction})


async def file_read_stream(file_path: str) -> AsyncGenerator[bytes, Any]:
    """
    Reading a byte chunk from a CSV file

    :param file_path: str
    :return: AsyncGenerator[bytes, Any]
    """
    async with aiofiles.open(file_path, 'rb') as f:
        while chunk := await f.read(1024 * 1024):
            yield chunk
