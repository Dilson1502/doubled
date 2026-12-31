# Record the voice of the videos on this computer. docs/VOICES.md has the
# licenses. The context is this folder.
FROM python:3.13-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir piper-tts==1.9.3
WORKDIR /voices
COPY voices.sha256 .
# Download the exact files whose licenses were read.
RUN url="https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29" \
    && for voice in \
      es/es_ES/davefx/medium/es_ES-davefx-medium \
      en/en_US/joe/medium/en_US-joe-medium; do \
      curl -fsSLO "${url}/${voice}.onnx" \
        && curl -fsSLO "${url}/${voice}.onnx.json" \
        || exit 1; \
    done \
    && sha256sum --check voices.sha256
ENV PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /repo
ENTRYPOINT ["python", "scripts/record_narration.py"]
