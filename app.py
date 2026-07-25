"""
FastAPI backend for the Scholarship Finder web app.

Exposes a single endpoint, POST /api/recommend, which takes a
student's details from the frontend form, runs them through the
existing LangGraph agent (scholarship_agent.py, unchanged core logic),
and returns the AI-generated recommendation text.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from scholarship_agent import run_scholarship_agent

app = FastAPI(title="Scholarship Finder API")

# Allow the frontend (served from anywhere during local dev) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StudentRequest(BaseModel):
    name: str = Field(default="Student")
    course: str
    percentage: float
    income: int
    state: str
    category: str
    gender: str = "any"
    year: str


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/recommend")
def recommend(payload: StudentRequest):
    try:
        result = run_scholarship_agent(payload.dict())
        return {
            "name": result.get("name"),
            "eligible_scholarships_raw": result.get("eligible_scholarships"),
            "recommendation": result.get("final_response"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Serve the frontend static files at the root, so the whole app can be
# run from a single process during local development:
#   http://localhost:8000/  -> frontend
#   http://localhost:8000/api/recommend -> backend API
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app.mount("/", StaticFiles(directory=BASE_DIR, html=True), name="frontend")
