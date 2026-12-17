FROM python:3.11-slim

WORKDIR /app

# Legacy requirements.txt pulls optional ML stacks (tensorflow/spacy/brain).
# Runtime image keeps the payments FastAPI surface runnable.
COPY requirements.runtime.txt .
RUN pip install --no-cache-dir -r requirements.runtime.txt

COPY app ./app
WORKDIR /app/app

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
