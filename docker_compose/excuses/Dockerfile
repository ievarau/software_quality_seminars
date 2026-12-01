# ---------------------------------------------------------------
# Dramatic Excuse Generator - Shiny for Python in a Docker container
# ---------------------------------------------------------------

# 1. Base image: a small official Python image (Debian "slim")
FROM python:3.12-slim

# 2. Sensible Python defaults inside containers
#    - no .pyc files, unbuffered logs (so `docker logs` shows output immediately)
ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1 \
  PIP_NO_CACHE_DIR=1

# 3. Working directory inside the image
WORKDIR /app

# 4. Install dependencies FIRST (copy only requirements.txt)
#    -> Docker caches this layer; editing app.py does not trigger a reinstall
COPY requirements.txt .
RUN pip install -r requirements.txt

# 5. Copy the application code
COPY app.py .

# 6. Do not run as root: create an unprivileged user and switch to it
RUN useradd --create-home --uid 1000 appuser
USER appuser

# 7. Document the port the app listens on (does NOT publish it by itself)
EXPOSE 8000

# 8. Let Docker check that the app actually answers
#HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
#  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/')" || exit 1

# 9. Start the app. --host 0.0.0.0 is essential: listen on all interfaces,
#    not only on the container's own localhost
CMD ["shiny", "run", "--host", "0.0.0.0", "--port", "8000", "app.py"]
