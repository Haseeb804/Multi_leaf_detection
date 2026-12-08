# LeafCare AI frontend

Responsive React + Vite + TypeScript interface for the LeafCare API, including analysis, source-linked advice, sign up/sign in, and PostgreSQL-backed account history.

## Setup

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL` to the backend origin. The OpenRouter key belongs only in the backend `.env`; do not put it in a `VITE_` variable. `VITE_API_KEY` is optional and is only for deployments that intentionally expose a shared API key to browser clients.

Set `VITE_USE_MOCK=true` to work without the backend. The default mock is a successful mango analysis. Use query strings to inspect other states: `?mock=onion`, `?mock=uncertain`, `?mock=healthy`, and `?mock=error`.

## Build

```powershell
npm run build
npm run preview
```

Sign-up and sign-in use `/api/auth/signup` and `/api/auth/signin`. Access tokens stay in browser storage; refresh tokens are held in an HTTP-only cookie. Signed-in analysis history is loaded from `/api/history`.