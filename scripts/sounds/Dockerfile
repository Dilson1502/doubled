# Record the sounds and the music of the game on this computer.
# docs/SOUNDS.md tells where each one comes from.
FROM python:3.13-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir numpy==2.6.0
ENV PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /repo
ENTRYPOINT ["python", "scripts/record_sounds.py"]
