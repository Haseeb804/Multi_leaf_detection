# LeafCare AI

LeafCare identifies leaf classes for mango, onion, and sugarcane using the supplied traditional-ML models, then offers source-grounded recommendations through OpenRouter. The PostgreSQL database already has the required auth, prediction, recommendation, refresh-token, chat, feedback, and recommendation-cache tables; the backend verifies this schema and does not create or alter it.

## Start the backend

See [backend setup](leaf_backend/README.md). Configure the ignored root `.env` with the PostgreSQL credentials, a unique `JWT_SECRET`, and `OPENROUTER_API_KEY`, then run:

```powershell
leaf_backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir leaf_backend --reload --port 8000
```

## Start the frontend

See [frontend setup](leafcare-frontend/README.md). Install the frontend dependencies yourself, set `VITE_API_BASE_URL=http://localhost:8000`, and start Vite:

```powershell
cd leafcare-frontend
npm install
npm run dev
```

The interface will be available at `http://localhost:5173`.

## Important model caveats

The onion model has limited test performance (macro-F1 0.343), and its results are prominently marked low reliability. The crop classifier only recognizes the three supported crops. Model scores are not guaranteed probabilities. Do not apply a chemical based solely on model-generated advice; consult a local agricultural extension officer and follow product labels and local regulations.