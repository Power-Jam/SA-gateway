# build stage: compile wheels (spidev, sysv_ipc, ...) - gcc stays out of the final image
FROM python:3.11-slim-bookworm AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip wheel --no-cache-dir -w /wheels "gpiod>=2.2.2,<3" adafruit-blinka adafruit-circuitpython-rfm9x spidev

FROM python:3.11-slim-bookworm
RUN --mount=type=bind,from=build,source=/wheels,target=/wheels \
    pip install --no-cache-dir --no-index --find-links=/wheels /wheels/*.whl
WORKDIR /app
COPY forwarder.py .
CMD ["python", "-u", "forwarder.py"]
