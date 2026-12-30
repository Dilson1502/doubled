FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV PYTHONPATH=/app \
    PYTHONUTF8=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTEST_ADDOPTS="-p no:cacheprovider"
COPY src/ src/
COPY tests/ tests/
USER nobody
EXPOSE 8000
# Keep no access log: the invitation of a room travels in addresses. Run one
# process only: the rooms that are being played live in its memory. Refuse at
# once the messages that are much longer than a valid one.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--no-access-log", "--ws-max-size", "16384"]
