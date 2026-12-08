FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir 'psycopg[binary]>=3.2,<4' 'fastapi>=0.115,<1' 'uvicorn>=0.34,<1'
COPY app.py /app/
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8095"]
