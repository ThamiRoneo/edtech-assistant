# Deployment

## Managed infra (recommended)
- DB: Managed Postgres with pgvector (Neon/Supabase/RDS). Set DATABASE_URL with sslmode=require.
- Redis: Managed Redis (Upstash/ElastiCache). Set REDIS_URL with TLS/auth.
- Frontend: Vercel (set NEXT_PUBLIC_API_URL to backend). No frontend service in compose.
- Secrets: Use platform secret manager/CI secrets. Never commit .env.prod.
- TLS: Use platform LB or Caddy (see Caddyfile).

## Local object storage (MinIO)
The local compose stack runs MinIO (`minio` on `127.0.0.1:9000`, console `127.0.0.1:9001`)
and a one-shot `minio-init` service that creates the `opengrade-uploads` bucket (private).
Backend/celery wait for MinIO healthy + init completed before starting.
- In-stack S3 endpoint: `S3_ENDPOINT=http://minio:9000` (see `.env.example`, copy to `.env`).
- Host-run backend against local MinIO: `S3_ENDPOINT=http://localhost:9000`.
- Dev-only credentials default to `minioadmin/minioadmin` — change them outside local dev.
- Real AWS S3: leave `S3_ENDPOINT` empty, set `S3_REGION` and `S3_FORCE_PATH_STYLE=false`.
  Production (`ENVIRONMENT=production`) requires `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET`.

## Steps
1. Copy infra/.env.prod.example to infra/.env.prod and fill values.
2. Run migrations: `alembic upgrade head` (or via migrate service).
3. Deploy backend/celery via container platform; frontend to Vercel.
4. Configure CORS_ORIGINS to frontend domain, TRUSTED_PROXIES for LB.
5. Verify /health, /livez, /readyz, /metrics.
