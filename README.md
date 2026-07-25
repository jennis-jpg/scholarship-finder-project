# ScholarSync AI — Scholarship Recommendation Agent

A full-stack AI-powered scholarship recommendation web app built using **LangGraph, FastAPI, Groq LLM, and a scholarship dataset**.

Students enter their details (course, percentage, income, state, category, gender, and year). The AI agent analyzes eligibility rules, filters suitable scholarships, and generates personalized scholarship recommendations.

## Project Structure

```
scholarship-finder-project/

├── app.py                 # FastAPI backend API
├── scholarship_agent.py   # LangGraph AI agent logic
├── Scholarship.csv        # Scholarship dataset
├── requirements.txt       # Python dependencies

├── index.html             # Student form + results UI
├── style.css              # Frontend styling
├── script.js              # API calls and result rendering

└── README.md
```

## About the AI Agent

The project uses a LangGraph workflow:

```
Student Details
       |
       ↓
Intake Node
       |
       ↓
Eligibility Node
       |
       ↓
Recommendation Node (Groq LLM)
       |
       ↓
Final Scholarship Recommendations
```

## What changed from the notebook

### Unchanged:

* `StudentState`
* `intake_node`
* `eligibility_node`
* `recommendation_node`
* LangGraph workflow:

  ```
  intake → eligibility → recommendation → END
  ```
* Scholarship filtering logic
* LLM recommendation prompt

### Changed:

* Groq API key is now read using an environment variable:

  ```
  GROQ_API_KEY
  ```
* Scholarship CSV is loaded from the project directory instead of Google Colab upload.
* Added `run_scholarship_agent(student_data)` function for FastAPI integration.

---

# 1. Local Setup

## Install dependencies

```bash
pip install -r requirements.txt
```

## Set Groq API Key

Linux/Mac:

```bash
export GROQ_API_KEY="your-groq-api-key"
```

Windows:

```bash
set GROQ_API_KEY=your-groq-api-key
```

## Run Backend

```bash
uvicorn app:app --reload --port 8000
```

The application will run at:

```
http://localhost:8000/
```

The FastAPI backend serves the frontend, so no separate frontend server is required.

---

# 2. API Reference

## POST `/api/recommend`

Request:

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

Response:

```json
{
  "name": "Anu",
  "eligible_scholarships_raw": "...",
  "recommendation": "..."
}
```

## GET `/api/health`

Health check endpoint:

```json
{
  "status": "ok"
}
```

---

# 3. Deployment (Render)

The application can be deployed as a single Python web service.

### Build Command

```bash
pip install -r requirements.txt
```

### Start Command

```bash
uvicorn app:app --host 0.0.0.0 --port 10000
```

### Environment Variable

Add:

```
GROQ_API_KEY = your_groq_api_key
```

Render automatically deploys the application whenever changes are pushed to GitHub.

---

# 4. Scholarship Dataset

`Scholarship.csv` contains scholarship information including:

* Scholarship Name
* Provider
* Course
* Minimum Percentage
* Maximum Family Income
* State
* Category
* Gender
* Year
* Documents
* Amount
* Deadline
* Application Link

Keep the column names unchanged because the eligibility filtering logic reads these columns directly.

---

# 5. Security

Never upload your actual Groq API key to GitHub.

Use:

* Environment variables locally
* Render Environment Variables for deployment

---

# Technologies Used

* Python
* FastAPI
* LangGraph
* LangChain
* Groq LLM
* Pandas
* HTML/CSS/JavaScript
* Render Deployment

## Live Demo

https://scholarsync-qze8.onrender.com
