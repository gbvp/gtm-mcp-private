FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system mcp
COPY server.py .
USER mcp
ENTRYPOINT ["python", "/app/server.py"]
