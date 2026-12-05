FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m nexus && mkdir /data && chown nexus /data
COPY backend ./backend
COPY experiments/load/http/report.json ./experiments/load/http/report.json
USER nexus
EXPOSE 8000
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
