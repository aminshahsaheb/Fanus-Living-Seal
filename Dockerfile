FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The app writes its state file and the ledger baseline into /app, so the unprivileged user owns it.
RUN useradd --create-home --uid 10001 fanus && chown -R fanus:fanus /app
USER fanus

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/status', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "fanus.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
