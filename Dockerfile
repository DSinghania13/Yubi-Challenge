FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=.

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --timeout 60 -r requirements.txt

COPY src/ ./src/
COPY tests/ ./tests/

CMD ["sh", "-c", "python -m pytest -v && python -m src.main"]
