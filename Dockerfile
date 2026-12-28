FROM python:3.12-alpine
WORKDIR /app
COPY exporter.py .
EXPOSE 9118
CMD ["python3", "exporter.py", "--log", "/var/log/nginx/access.json", "--port", "9118"]
