# Scholarship Finder — Full-Stack App

A full-stack web app around your LangGraph scholarship recommendation agent.
Students fill out a form (course, percentage, income, state, category,
gender, year), the backend runs it through the **unchanged** LangGraph
agent from your notebook, and the frontend displays the AI-generated
scholarship recommendations.

```
scholarship-finder-project/
│
├── frontend/
│   ├── index.html        # Student form + results UI
│   ├── style.css
│   └── script.js         # Calls the backend API, renders results
│
├── backend/
│   ├── app.py             # FastAPI app (the API layer)
│   ├── scholarship_agent.py   # Your LangGraph logic (StudentState, nodes, graph)
│   ├── requirements.txt
│   └── data/
│       └── Scholarship.csv   # Your real dataset (20 scholarships)
│
└── README.md
```

## What changed vs. the notebook (and what didn't)

**Unchanged:** `StudentState`, `intake_node`, `eligibility_node`,
`recommendation_node`, the recommendation prompt sent to the LLM, and the
`StateGraph` wiring (`intake → eligibility → recommendation → END`) are
copied over as-is into `backend/scholarship_agent.py`.

**Changed (only plumbing, not logic):**
- The Groq API key is read from an environment variable (`GROQ_API_KEY`)
  instead of an interactive `getpass()` prompt (Colab-only pattern).
- The CSV is loaded from `backend/data/Scholarship.csv` instead of
  `google.colab.files.upload()`.
- A new `run_scholarship_agent(student_data)` function wraps
  `graph.invoke(...)` so the FastAPI layer has a clean entry point.

## 1. Local setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

# Set your Groq API key (get one at https://console.groq.com)
export GROQ_API_KEY="your-groq-api-key"     # Windows: set GROQ_API_KEY=your-groq-api-key

uvicorn app:app --reload --port 8000
```

`backend/data/Scholarship.csv` is your real dataset (20 scholarships) with
columns: `Scholarship`, `Provider`, `Course`, `Min Percentage`,
`Max Family Income`, `State`, `Category`, `Gender`, `Year`, `Documents`,
`Amount`, `Deadline`, `Application Link`. If you add more rows or a new
scholarship source later, keep these exact column names — the filtering
logic in `eligibility_node` reads them directly.

### Frontend

The FastAPI app already serves the frontend for you — once the backend is
running, just open:

```
http://localhost:8000/
```

(No separate frontend server needed for local dev. If you prefer to serve
the frontend separately, e.g. with `python -m http.server` from the
`frontend/` folder, set `window.API_BASE_URL = "http://localhost:8000"` at
the top of `script.js`, or add it via a `<script>` tag before
`script.js` in `index.html`.)

## 2. API reference

**POST** `/api/recommend`

Request body:
```json
{
  "name": "Anu",
  "course": "Engineering",
  "percentage": 82.5,
  "income": 300000,
  "state": "Karnataka",
  "category": "sc",
  "gender": "female",
  "year": "1"
}
```

Response body:
```json
{
  "name": "Anu",
  "eligible_scholarships_raw": "...raw filtered dataframe text...",
  "recommendation": "...LLM-formatted recommendation text..."
}
```

**GET** `/api/health` — simple health check, returns `{"status": "ok"}`.

## 3. Deployment

This app is two deployable pieces: a stateless FastAPI backend and static
frontend files. A few common options:

### Option A — Single service (simplest)
Since `app.py` already mounts the `frontend/` folder as static files, you
can deploy the whole `backend/` folder (with `frontend/` sitting next to
it, as in this repo) as one service on any Python host:
- **Render / Railway / Fly.io:** point the start command at
  `uvicorn app:app --host 0.0.0.0 --port $PORT`, set `GROQ_API_KEY` as an
  environment variable/secret.
- **Docker:**
  ```dockerfile
  FROM python:3.11-slim
  WORKDIR /app
  COPY backend/ /app/backend/
  COPY frontend/ /app/frontend/
  WORKDIR /app/backend
  RUN pip install --no-cache-dir -r requirements.txt
  ENV PORT=8000
  CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
  ```

### Option B — Split deployment
- Deploy `backend/` (FastAPI) to Render/Railway/Fly.io/EC2 as above, but
  remove the `app.mount("/", StaticFiles(...))` line from `app.py` since
  a separate host will serve the frontend.
- Deploy `frontend/` as static files to Vercel/Netlify/GitHub Pages/S3.
- In `frontend/script.js` (or a small `<script>` block added to
  `index.html`), set `window.API_BASE_URL` to your deployed backend's
  URL, e.g. `https://your-backend.onrender.com`.
- In `backend/app.py`, tighten `allow_origins=["*"]` to your actual
  frontend domain for production.

## 4. Environment variables

| Variable       | Required | Description                          |
|----------------|----------|---------------------------------------|
| `GROQ_API_KEY` | Yes      | API key for the Groq-hosted LLM used by `recommendation_node`. |

Never commit your real `GROQ_API_KEY` to source control — use a `.env`
file locally (loaded via your shell or a tool like `python-dotenv`) and
your hosting provider's secrets manager in production.
