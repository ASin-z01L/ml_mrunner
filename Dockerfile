FROM python:3.14-slim AS builder

RUN pip install --no-cache-dir uv

WORKDIR /ml-mrunner

ARG DEVICE=cpu

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --extra ${DEVICE}


FROM python:3.14-slim

RUN groupadd -g 1000 ml-group && \
    useradd -u 1000 -g ml-group -m -s /bin/bash ml-user && \
    mkdir -p /ml-mrunner/data/in /ml-mrunner/data/out /ml-mrunner/data/models && \
    chown -R ml-user:ml-group /ml-mrunner

WORKDIR /ml-mrunner

COPY --from=builder --chown=ml-user:ml-group /ml-mrunner/.venv /ml-mrunner/.venv
COPY --chown=ml-user:ml-group ./app ./app

ENV PATH="/ml-mrunner/.venv/bin:$PATH"

USER ml-user

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
