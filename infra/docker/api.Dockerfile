FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml alembic.ini ./
COPY services ./services
COPY data ./data
COPY infra/docker/entrypoint.sh ./entrypoint.sh
RUN pip install --no-cache-dir . && chmod +x ./entrypoint.sh

EXPOSE 8000
CMD ["./entrypoint.sh"]
