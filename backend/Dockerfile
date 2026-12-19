# ShopLite Backend API — multi-stage build (builder + runtime).
#
# Build:    docker build -t shoplite/api:local ./backend
# Runtime:  Runs as non-root UID 10001, no shell tools required at runtime.

# ---------------------------------------------------------------------------
# Stage 1: builder — install pinned dependencies into a clean prefix
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

COPY requirements.txt .

# Install into a standalone prefix so we can copy only what's needed
# (no pip, no build tooling) into the final image.
RUN pip install --prefix=/install --no-warn-script-location -r requirements.txt

# ---------------------------------------------------------------------------
# Stage 2: runtime — python:3.12-slim, non-root, healthchecked
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

# Create a dedicated unprivileged user/group (no home dir needed, no login shell)
RUN groupadd --gid 10001 appgroup && \
    useradd --uid 10001 --gid appgroup --no-create-home --shell /usr/sbin/nologin appuser

# Copy only the installed dependencies from the builder stage
COPY --from=builder /install /usr/local

# Copy application source (no secrets, no .env — enforced by .dockerignore)
WORKDIR /app
COPY --chown=appuser:appgroup app ./app

# Drop privileges: all subsequent instructions (and the container) run as appuser
USER appuser

EXPOSE 8000

# Container-native healthcheck: hits the app's own /api/health endpoint,
# which verifies Postgres + Redis connectivity. No curl needed (python builtin).
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

# No ENTRYPOINT shell script; uvicorn handles SIGTERM gracefully out of the box.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
