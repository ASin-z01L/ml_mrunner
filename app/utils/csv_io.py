import csv
import aiofiles
from typing import Iterator, Any, AsyncGenerator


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


async def file_read_stream(file_path: str) -> AsyncGenerator[bytes, Any]:
    """
    Reading a byte chunk from a CSV file

    :param file_path: str
    :return: AsyncGenerator[bytes, Any]
    """
    async with aiofiles.open(file_path, 'rb') as f:
        while chunk := await f.read(1024 * 1024):
            yield chunk
