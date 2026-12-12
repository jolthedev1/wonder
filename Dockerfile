# Wonder HQ: one small container. Code and guidance live in the image; everything Wonder makes or records lives on the volume at /data
# (see wonder/cloud.py and docs/cloud.md). No database, no worker service, no GPU: all substantial inference goes through OpenRouter.
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 \
    WONDER_DATA=/data WONDER_HOST=0.0.0.0 TZ=Europe/London

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# Code, guidance, brand, theme, settings, owner authorisations. Seed data (editions, register, Notion snapshot) is copied too: it is linked
# into the volume on the very first boot only, and never overwrites the volume afterwards. .dockerignore keeps secrets and scratch out.
COPY . .

# The platform sets PORT; HQ answers /healthz without authentication (nothing else is public).
EXPOSE 8777
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8777')+'/healthz',timeout=4)"
CMD ["python", "-m", "wonder.cloud", "boot"]
