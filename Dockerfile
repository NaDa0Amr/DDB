FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi==0.115.12 uvicorn==0.34.2 "psycopg[binary]==3.2.9" "pydantic[email]==2.11.5"
COPY main.py schema.sql index.html ./
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
