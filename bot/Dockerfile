FROM python:3.15-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

COPY bot/pyproject.toml .
COPY bot/uv.lock .

COPY timetable /timetable

RUN uv sync --frozen

COPY bot/src src

CMD [ "uv", "run", "-m", "src" ]