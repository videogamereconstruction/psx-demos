FROM --platform=linux/amd64 debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends make libzstd1 libgmp10 libmpfr6 libmpc3 zlib1g ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /w
