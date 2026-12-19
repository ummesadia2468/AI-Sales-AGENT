FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY ai_services ./ai_services
COPY crawlers ./crawlers
COPY catalogue ./catalogue
COPY database ./database
COPY auth ./auth
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,httpx; p=os.getenv('PORT','8000'); r=httpx.get(f'http://127.0.0.1:{p}/health',timeout=3); raise SystemExit(0 if r.status_code==200 else 1)"
CMD ["sh", "-c", "exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips=*"]

