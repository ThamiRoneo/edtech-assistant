# opengradeloop frontend

Next.js 16 + React 19 + TypeScript + Tailwind CSS v4 + Clerk auth.

Application routes are in `src/app`; shared components are in `src/components`; API helpers are in `src/lib`.

## Local development

```bash
cd frontend
corepack enable
pnpm install --frozen-lockfile
```

Create `frontend/.env.local` (ignored by git):

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=<clerk-publishable-key>
CLERK_SECRET_KEY=<clerk-secret-key>
NEXT_PUBLIC_DEMO_MODE=false
```

- `NEXT_PUBLIC_API_URL` defaults to `http://localhost:8000/api/v1`.
- `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, and other `NEXT_PUBLIC_*` values are inlined at **build time**.
- `CLERK_SECRET_KEY` is server-only and must not be exposed to client components. App routes (`/dashboard`, `/submit`, …) are protected by Clerk (`src/proxy.ts` + `auth.protect()` in the `(app)` layout) and require it at runtime; without it, public pages still render but protected routes error.
- `NEXT_PUBLIC_DEMO_MODE=true` (build-time) disables Clerk protection and enables the backend demo-token flow instead — for local demos/E2E only, and only with backend `DEMO_MODE=true`. Default `false`.
- Keep real keys in local environment files or deployment secrets; do not commit them.

```bash
pnpm dev  # http://localhost:3000
```

## Checks and production build

```bash
pnpm lint
pnpm build
pnpm start
```

`pnpm build` produces a standard Next.js production build. Because `next.config.ts` sets `output: "standalone"`, it also emits `.next/standalone`. `.next/static` and `public` must be served alongside the standalone server. `pnpm start` runs Next.js in production against the regular `.next` output.

## Routes emitted by `pnpm build`

- `/` — landing page
- `/_not-found` — Next.js not-found page
- `/assess` — adaptive practice
- `/dashboard` — dashboard
- `/home` — redirects to `/`
- `/mastery` — mastery and gap reports
- `/submit` — submit work
- `/tutor` — Socratic tutor
- `/sign-in/[[...sign-in]]` — Clerk sign-in (dynamic)
- `/sign-up/[[...sign-up]]` — Clerk sign-up (dynamic)

## Styling

Tailwind CSS v4 is configured in `src/app/globals.css`. Typography uses the committed system font stack; no external Geist font is downloaded.

## Deployment

### Vercel

Set at least `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, and `CLERK_SECRET_KEY`. Because API and `NEXT_PUBLIC_*` values are baked in at build time, set `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` before building. `CLERK_SECRET_KEY` remains a server-side deployment secret. Ensure backend `CORS_ORIGINS` allows the frontend origin.

### Standalone container

`frontend/Dockerfile` builds the standalone output, copies `.next/standalone`, `.next/static`, and `public`, and starts `node server.js`. The container exposes `PORT=3000`. Build-time `NEXT_PUBLIC_*` values must be present when `pnpm build` runs inside the image; runtime server secrets belong in container secrets.

This repository has no frontend service in local Docker Compose or `render.yaml`; frontend deployment is external (for example Vercel) or a separately built container.
