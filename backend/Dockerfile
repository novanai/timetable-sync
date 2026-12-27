FROM python:3.15-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

RUN apt-get update && apt-get install -y gcc git curl

COPY backend/pyproject.toml .
COPY backend/uv.lock .

COPY timetable /timetable
COPY rubric /rubric

RUN uv sync --frozen

COPY backend/src src

ENV PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus

COPY backend/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

CMD ["/entrypoint.sh"]
