FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir 'psycopg[binary]==3.2.9'
COPY dtm.py .
ENTRYPOINT ["python", "-u", "/app/dtm.py"]
