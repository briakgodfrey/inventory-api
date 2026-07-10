# Slim base image: smaller attack surface and faster pulls than the full
# python image, which matters both for CI speed and for anyone auditing
# what's actually in the container.
FROM python:3.12-slim

WORKDIR /app

# Copy requirements first and install before copying the rest of the code.
# Docker caches layers by content hash: as long as requirements.txt doesn't
# change, this layer is reused across builds even when app code changes,
# so `docker build` after a code-only edit doesn't reinstall every dependency.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run as a non-root user. Running containers as root is a common, avoidable
# security smell — if the app is ever compromised, root-in-container is a
# meaningfully worse starting point for an attacker than an unprivileged user.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
