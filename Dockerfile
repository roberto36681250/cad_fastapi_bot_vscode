FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY fastapi_cad.py .
ENV PORT=8080
CMD ["uvicorn", "fastapi_cad:app", "--host", "0.0.0.0", "--port", "8080"]
