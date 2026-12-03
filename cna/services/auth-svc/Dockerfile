FROM python:3.12-slim

WORKDIR /srv/auth

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts

RUN mkdir -p /srv/auth/data

ENV PYTHONUNBUFFERED=1
ENV AUTH_DB_PATH=/srv/auth/data/auth.sqlite3

EXPOSE 8003

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
