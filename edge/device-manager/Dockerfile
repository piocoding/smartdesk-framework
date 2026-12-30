FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir docker smbus2
COPY hal ./hal
COPY device-manager/manager.py .
CMD ["python", "-u", "manager.py"]