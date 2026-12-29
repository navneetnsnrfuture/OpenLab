FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && useradd --uid 10001 --create-home appuser
COPY __init__.py main.py model.py engine.py intelligence.py /app/backend/
USER 10001
EXPOSE 8000
CMD ["uvicorn","backend.main:create_app","--factory","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers","--limit-concurrency","20","--timeout-keep-alive","5"]
