FROM python:3.11-slim

WORKDIR /app

COPY src ./src
COPY alembic ./alembic
COPY alembic.ini requirements.txt ./

RUN pip install --upgrade pip==24.3.1 && \
    pip install -r requirements.txt

ENV PYTHONPATH=/app/src

EXPOSE 8000

CMD ["python", "src/main.py"]