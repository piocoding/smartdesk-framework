FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt smbus2
COPY hal ./hal
COPY drivers/ads1115/driver.py .
CMD ["python", "-u", "driver.py"]