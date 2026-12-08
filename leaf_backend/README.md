# LeafCare AI backend

FastAPI service for two-stage crop/disease inference, PostgreSQL-backed accounts and history, and source-grounded recommendations through OpenRouter.

## Setup

Use Python 3.12 or 3.13. The models were serialized with scikit-learn 1.6.1; keep that version when loading them. From the repository root:

```powershell
py -3.13 -m venv leaf_backend/.venv
leaf_backend/.venv/Scripts/python.exe -m pip install -r leaf_backend/requirements-dev.txt
Copy-Item leaf_backend/.env.example .env
```

Fill in the PostgreSQL password, a random `JWT_SECRET`, and `OPENROUTER_API_KEY` in the root `.env`. The model ZIPs supplied for this project have already been extracted into `leaf_backend/models`; `leaf_features.py` is in `leaf_backend/app/ml/`.

The service checks the existing `public` schema at startup. It expects `users`, `refresh_tokens`, `predictions`, `recommendations`, `chat_messages`, `prediction_feedback`, and `recommendation_cache`; it does not create or alter tables.

## Run

From the repository root:

```powershell
leaf_backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir leaf_backend --reload --port 8000
```

Run the test suite with:

```powershell
leaf_backend/.venv/Scripts/python.exe -m pytest leaf_backend/tests -q
```

## Environment

See [`../leaf_backend/.env.example`](.env.example) for all settings. Important additions for this deployment are `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_NAME`, and `JWT_SECRET`. Keep `.env` local and never add it to source control. The OpenRouter key is read only by the backend.

## Endpoints

```powershell
curl.exe http://localhost:8000/api/health
curl.exe http://localhost:8000/api/meta
curl.exe -F "image=@leaf.jpg" http://localhost:8000/api/predict
curl.exe -H "Content-Type: application/json" -d '{"crop":"Mango","disease":"Anthracnose","language":"en","stream":false}' http://localhost:8000/api/recommend
curl.exe -H "Content-Type: application/json" -d '{"crop":"Mango","disease":"Anthracnose","question":"What should I monitor?","language":"en","history":[]}' http://localhost:8000/api/recommend/chat
curl.exe -H "Content-Type: application/json" -d '{"full_name":"A Farmer","email":"farmer@example.com","password":"a-long-example-password"}' http://localhost:8000/api/auth/signup
curl.exe -H "Content-Type: application/json" -d '{"email":"farmer@example.com","password":"a-long-example-password"}' http://localhost:8000/api/auth/signin
```

For streamed advice, send `"stream":true` to `/api/recommend` and consume `text/event-stream`. Signed-in users can call `/api/history`, `DELETE /api/history`, and `DELETE /api/history/{prediction_id}` with the returned bearer access token.

## Trusted documents

Put `.md` or `.txt` documents in `knowledge_base/`. Optional first lines are `title:`, `publisher:`, and `url:`. Separate the header from the body with a blank line. The local retriever chunks long files and ranks passages with BM25. See [`knowledge_base/README.md`](knowledge_base/README.md).

## Known limitations

- Onion classification is weak (test macro-F1 0.343); treat these predictions as lower reliability.
- The crop classifier only recognizes mango, onion, and sugarcane; unfamiliar images can still be assigned to one of them.
- Recommendations are AI-generated from retrieved references and are not an agricultural diagnosis. Verify with a local extension officer before applying chemicals; obey labels and local regulations.
- The in-memory rate limiter is per process. Recommendation caching is persisted in the existing PostgreSQL cache table.
- Images are not stored in full; signed-in history keeps a small thumbnail and the image hash.