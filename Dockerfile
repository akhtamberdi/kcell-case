FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# для образа с тестами: --build-arg REQUIREMENTS=requirements-dev.txt
ARG REQUIREMENTS=requirements.txt
COPY requirements*.txt .
RUN pip install --no-cache-dir -r ${REQUIREMENTS}

COPY . .

EXPOSE 8000
# PORT задаёт хостинг (например, Render), локально — 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
