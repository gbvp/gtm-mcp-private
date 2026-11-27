FROM python:3.12-slim
WORKDIR /app
COPY requirements-remote.txt .
RUN pip install --no-cache-dir -r requirements-remote.txt \
    && useradd --system --uid 10001 mcp \
    && install -d -m 0700 -o mcp -g mcp /data
COPY server.py remote.py .
USER mcp
EXPOSE 8080
CMD ["uvicorn", "remote:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
