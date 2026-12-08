FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pytest.ini .
COPY config ./config
COPY common ./common
COPY api ./api
COPY data ./data
COPY tests ./tests
COPY scripts ./scripts
CMD ["python", "-m", "pytest"]
