# ShopLite — Containerized E-Commerce Platform

A production-ready, containerized e-commerce demo stack built for AWS deployment. Every component runs in its own container, orchestrated by Docker Compose, with a CI/CD pipeline that builds, scans, and pushes hardened images.

---

## Architecture

```mermaid
flowchart LR
    subgraph EXT["🌐 External"]
        Client((Client Browser))
    end

    subgraph DMZ["📦 DMZ (published)"]
        Nginx["🟦 Nginx Reverse Proxy\nPort 80 (HOST_PORT)"]
    end

    subgraph APP["🛠️ Application Network (web)"]
        FE["⚛️ Frontend\nReact + Nginx\nPort 80"]
        API["🐍 API\nFastAPI + Uvicorn\nPort 8000"]
    end

    subgraph DATA["🔒 Internal Data Network (data, internal)"]
        PG[("🐘 PostgreSQL 16\nPort 5432\nVolume: db_data")]
        RD[("🔴 Redis 7\nPort 6379\nVolume: redis_data")]
    end

    Client -->|HTTP :80| Nginx
    Nginx -->|/api/*| API
    Nginx -->|/*| FE
    API -->|SQL| PG
    API -->|Cache| RD
    FE -.->|HMR (dev only)| API

    classDef ext fill:#fff3e0,stroke:#ef6c00,stroke-width:2px;
    classDef dmz fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;
    classDef app fill:#e3f2fd,stroke:#1565c0,stroke-width:2px;
    classDef data fill:#fce4ec,stroke:#c2185b,stroke-width:2px;
    class Client ext;
    class Nginx dmz;
    class FE,API app;
    class PG,RD data;
```

**Key architectural decisions:**
- **Single published port (80)**: Only Nginx is exposed. Everything else lives on internal Docker networks.
- **Internal data network**: The `data` network is marked `internal: true` — Postgres and Redis have zero host or external reachability.
- **Non-root containers**: API runs as UID 10001; Nginx and Frontend run as `nginx` user.
- **Environment-only config**: No secrets baked into images — all configuration via `.env` at runtime.
- **Health checks everywhere**: DB, Redis, API, and Nginx all have native healthchecks.
- **Dev vs Prod separation**: `compose.override.yaml` (auto-loaded) enables hot reload; `compose.prod.yaml` adds resource limits and log rotation.

---

## Quick Start

### Prerequisites
- Docker ≥ 24.x with Compose v2 (`docker compose`)
- (Optional) `trivy` for local vulnerability scanning

### 1. Configure environment
```bash
cp .env.example .env
# Edit .env and set a strong POSTGRES_PASSWORD
```

### 2. Development (hot reload)
```bash
docker compose up -d --build
# Frontend: http://localhost (proxied via nginx → Vite dev server on 5173)
# API:      http://localhost/api
# API Docs: http://localhost/api/docs
```

### 3. Production (hardened)
```bash
COMPOSE_FILE=compose.yaml,compose.prod.yaml docker compose up -d --build
```

### 4. Verify
```bash
curl http://localhost/api/health
# {"status":"healthy","database":"connected","cache":"connected"}

curl http://localhost/api/products
# [{"id":1,"name":"Aero Mug 350ml",...}, ...]
```

---

## Ports & Services

| Service | Internal Port | Published | Purpose |
|---------|---------------|-----------|---------|
| Nginx | 80 | **HOST_PORT (default 80)** | Only published port — reverse proxy |
| Frontend (prod) | 80 | No | Static React build served by Nginx |
| Frontend (dev) | 5173 | No | Vite HMR dev server |
| API | 8000 | No | FastAPI application |
| PostgreSQL | 5432 | No | Primary database (internal network) |
| Redis | 6379 | No | Cache layer (internal network) |

---

## Environment Variables

See `.env.example` for the full list. **Never commit `.env`** — it's git-ignored.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `HOST_PORT` | No | `80` | Host port published by Nginx |
| `POSTGRES_DB` | No | `shoplite` | Database name |
| `POSTGRES_USER` | No | `shoplite` | Database user |
| `POSTGRES_PASSWORD` | **Yes** | — | **Must be set** — generate with `openssl rand -hex 16` |
| `API_PORT` | No | `8000` | API container port |
| `CACHE_TTL_SECONDS` | No | `60` | Redis cache TTL |
| `BACKUP_DIR` | No | `./backups` | Backup script output directory |
| `KEEP_BACKUPS` | No | `7` | Retention for backup rotation |

---

## Compose Files

| File | Purpose | Loaded By |
|------|---------|-----------|
| `compose.yaml` | Base stack (prod-ready defaults) | Always |
| `compose.override.yaml` | Dev overrides: hot reload, Vite, source mounts | `docker compose` (auto) |
| `compose.prod.yaml` | Prod hardening: CPU/mem limits, log rotation | `COMPOSE_FILE=compose.yaml,compose.prod.yaml` |

**To run production locally without the dev overrides:**
```bash
COMPOSE_FILE=compose.yaml,compose.prod.yaml docker compose up -d --build
```

---

## Database Backup & Restore

### Backup
```bash
./scripts/backup.sh
# Creates ./backups/shoplite_YYYYMMDD_HHMMSS.dump
```

### Restore
```bash
./scripts/restore.sh ./backups/shoplite_20250115_120000.dump
# ⚠️ Drops and recreates the public schema — destructive!
```

### Automate (cron example)
```bash
# Daily at 03:00, keep 7 days
0 3 * * * /path/to/shoplite/scripts/backup.sh && find /path/to/shoplite/backups -name '*.dump' -mtime +7 -delete
```

---

## Security & Vulnerability Scanning

### Local Trivy scan (zero fixable CRITICAL required)
```bash
# Scan all local images
trivy image --severity CRITICAL --ignore-unfixed shoplite/api:local shoplite/frontend:local

# Generate summary reports
trivy image --format template --template "@contrib/summary.tpl" \
  --severity CRITICAL,HIGH --ignore-unfixed shoplite/api:local > trivy-api-report.txt
trivy image --format template --template "@contrib/summary.tpl" \
  --severity CRITICAL,HIGH --ignore-unfixed shoplite/frontend:local > trivy-frontend-report.txt
```

### CI Pipeline (`.github/workflows/ci.yaml`)
- Runs on every push/PR to `main`
- Builds both images with BuildKit caching
- Fails on any **fixable CRITICAL** vulnerability (`--ignore-unfixed`)
- Verifies frontend image < 60 MB
- Spins up full compose stack for integration tests
- On version tags (`v*`), pushes to GHCR with provenance + SBOM
- Uploads Trivy reports as artifacts (30-day retention)

---

## Troubleshooting

### "Port 80 already in use"
```bash
# Change HOST_PORT in .env to something else (e.g., 8080)
HOST_PORT=8080
docker compose up -d
```

### "Database connection refused" / healthcheck fails
```bash
# Check db logs
docker compose logs db

# Common causes:
# - POSTGRES_PASSWORD not set in .env
# - Data volume has stale data from old schema
#   Fix: docker compose down -v && docker compose up -d  # destroys data!
```

### "Redis connection refused"
```bash
docker compose logs redis
# Usually means redis isn't healthy yet — wait for healthcheck (12 retries × 5s = 60s max)
```

### "Frontend shows blank page / 404 on refresh"
- **Production**: Nginx `try_files $uri $uri/ /index.html` handles SPA routing.
- **Dev**: Vite dev server handles HMR via websocket proxy (see `nginx/dev.conf`).

### "Image size > 60 MB (frontend)"
```bash
docker image ls shoplite/frontend:local
# If over 60MB, check:
# - .dockerignore excludes node_modules, .git, *.md, etc.
# - Builder stage doesn't leak devDependencies into serve stage
# - Using nginx:alpine (not full nginx)
```

### "API returns 503 on /api/health"
```bash
curl http://localhost/api/health
# Check which dependency is down:
# - "database": "unreachable" → db not healthy
# - "cache": "unreachable" → redis not healthy
docker compose ps --format "table {{.Service}}\t{{.Status}}\t{{.Health}}"
```

### "Changes to backend code not reflected (dev)"
```bash
# compose.override.yaml mounts ./backend:/app with uvicorn --reload
# If not working, rebuild: docker compose build api && docker compose up -d api
```

### "Permission denied on scripts"
```bash
chmod +x scripts/backup.sh scripts/restore.sh
```

---

## Project Structure

```
shoplite/
├── compose.yaml              # Base stack
├── compose.override.yaml     # Dev overrides (auto-loaded)
├── compose.prod.yaml         # Prod hardening
├── .env.example              # Template (commit this)
├── .env                      # Local secrets (git-ignored)
├── .gitignore
├── db/
│   └── init.sql              # Runs once on volume init
├── nginx/
│   ├── nginx.conf            # Main nginx config
│   ├── conf.d/
│   │   └── default.conf      # Prod routing (/api -> api, / -> frontend)
│   └── dev.conf              # Dev routing (/ -> frontend:5173)
├── backend/
│   ├── Dockerfile            # Multi-stage, non-root, healthchecked
│   ├── .dockerignore
│   ├── requirements.txt
│   └── app/
│       ├── main.py           # FastAPI entrypoint
│       ├── config.py         # Pydantic Settings (env-only)
│       ├── database.py       # asyncpg pool + queries
│       └── cache.py          # Redis async client + helpers
├── frontend/
│   ├── Dockerfile            # Multi-stage: builder -> dev -> serve (<60MB)
│   ├── nginx/
│   │   └── prod-site.conf    # Static file config for serve stage
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── App.css
│       └── index.css
├── scripts/
│   ├── backup.sh             # pg_dump to timestamped file
│   └── restore.sh            # pg_restore from file (destructive)
└── .github/workflows/
    └── ci.yaml               # Build, scan, test, push on tags
```

---

## License

MIT — use freely for learning, demos, or as a starter for your own projects.
