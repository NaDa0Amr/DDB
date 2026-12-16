FROM python:3.12-slim
WORKDIR /project
COPY app/requirements.txt app/
RUN pip install --no-cache-dir -r app/requirements.txt
COPY app/ app/
COPY db/ db/
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
