FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt gpiozero
COPY hal ./hal
COPY drivers/fan/driver.py .
CMD ["python", "-u", "driver.py"]