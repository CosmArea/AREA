FROM python:3.14.10

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .

CMD ["sh", "-c", "python -m src.db.migrate && exec python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"]