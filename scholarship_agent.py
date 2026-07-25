"""
Scholarship Finder - LangGraph Agent
------------------------------------
This module contains the SAME core logic that was in the original
Colab notebook (StudentState, intake_node, eligibility_node,
recommendation_node, and the compiled LangGraph graph).

Only the following non-logic changes were made so it can run as a
backend module instead of a notebook:
  1. The Groq API key is read from an environment variable instead
     of an interactive `getpass()` prompt.
  2. The scholarship CSV is loaded from ./data/Scholarship.csv
     instead of being uploaded via `google.colab.files.upload()`.
  3. intake_node's `input()` calls only run if the module is executed
     directly (for local CLI testing) - when called from the API,
     the state dict passed in already has the student's data, exactly
     like the notebook's original "API mode" branch already handled.

The eligibility filtering rules, the recommendation prompt sent to
the LLM, and the graph wiring (intake -> eligibility -> recommendation)
are unchanged from the notebook.
"""

import os
from typing import TypedDict

import pandas as pd
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END

# ---------------------------------------------------------------------
# Setup: LLM + scholarship data
# ---------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "Scholarship.csv")

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    groq_api_key=GROQ_API_KEY,
)

scholarship_df = pd.read_csv(CSV_PATH)


# ---------------------------------------------------------------------
# State definition (unchanged)
# ---------------------------------------------------------------------

class StudentState(TypedDict):
    name: str
    course: str
    percentage: float
    income: int
    state: str
    category: str
    gender: str
    year: str
    eligible_scholarships: str
    final_response: str


# ---------------------------------------------------------------------
# Node 1: Intake (unchanged logic; interactive input() only used when
# the state has no name yet, i.e. run directly from the command line)
# ---------------------------------------------------------------------

def intake_node(state: StudentState) -> StudentState:
    if state.get("name"):
        print("=== AI Scholarship Finder (API mode) ===")
        return {
            **state,
            "eligible_scholarships": state.get("eligible_scholarships", ""),
            "final_response": state.get("final_response", ""),
        }

    print("=== AI Scholarship Finder ===")
    name = input("Student Name: ")
    course = input("Course: ")
    percentage = float(input("Percentage: "))
    income = int(input("Family Income: "))
    state_name = input("State: ")
    category = input("Category: ")
    gender = input("Gender: ")
    year = input("Year: ")
    print("Gender entered:", gender)

    return {
        "name": name,
        "course": course,
        "percentage": percentage,
        "income": income,
        "state": state_name,
        "category": category,
        "gender": gender,
        "year": year,
        "eligible_scholarships": "",
        "final_response": "",
    }


# ---------------------------------------------------------------------
# Node 2: Eligibility filtering (unchanged logic)
# ---------------------------------------------------------------------

def eligibility_node(state: StudentState) -> StudentState:
    student_percentage = state["percentage"]
    student_income = state["income"]
    student_course = state["course"].lower()
    student_state = state["state"].lower()
    student_category = state["category"].lower()
    student_gender = state.get("gender", "any").lower()
    student_year = str(state["year"]).lower()

    eligible = scholarship_df[
        (scholarship_df["Min Percentage"] <= student_percentage)
        & (scholarship_df["Max Family Income"] >= student_income)
    ]

    print("Initial:", eligible.columns.tolist())

    engineering_branches = [
        "aiml",
        "cse",
        "computer science",
        "it",
        "ece",
        "eee",
        "engineering",
    ]

    if student_course in engineering_branches:
        eligible = eligible[
            (eligible["Course"].str.lower() == "any")
            | (eligible["Course"].str.contains("engineering", case=False, na=False))
            | (eligible["Course"].str.contains(student_course, case=False, na=False))
        ]
    else:
        eligible = eligible[
            (eligible["Course"].str.lower() == "any")
            | (eligible["Course"].str.contains(student_course, case=False, na=False))
        ]
    print("After course:", eligible.columns.tolist())

    def category_match(row):
        category = str(row["Category"]).lower()
        if category == "any":
            return True
        if student_category in category:
            return True
        return False

    eligible = eligible[eligible.apply(category_match, axis=1)]
    print("After category:", eligible.columns.tolist())

    if eligible.empty:
        return {
            **state,
            "eligible_scholarships": "NO_SCHOLARSHIPS_FOUND",
        }

    if "Gender" in eligible.columns:
        eligible = eligible[
            (eligible["Gender"].astype(str).str.lower() == "any")
            | (eligible["Gender"].astype(str).str.lower() == student_gender)
        ]

    eligible = eligible[
        (eligible["State"].str.lower() == "all")
        | (eligible["State"].str.lower().str.contains(student_state, na=False))
    ]

    def year_match(row):
        scholarship_year = str(row["Year"]).lower()
        if scholarship_year == "any":
            return True
        if student_year == scholarship_year:
            return True
        return False

    eligible = eligible[eligible.apply(year_match, axis=1)]

    if eligible.empty:
        result = "NO_SCHOLARSHIPS_FOUND"
    else:
        eligible = eligible.sort_values(by="Amount", ascending=False)
        result = eligible.to_string(index=False)

    return {
        **state,
        "eligible_scholarships": result,
    }


# ---------------------------------------------------------------------
# Node 3: Recommendation via LLM (unchanged logic)
# ---------------------------------------------------------------------

def recommendation_node(state: StudentState) -> StudentState:
    print("Entered recommendation node")

    if state["eligible_scholarships"] == "NO_SCHOLARSHIPS_FOUND":
        return {
            **state,
            "final_response": (
                "Sorry! No scholarships are currently available "
                "for your profile.\n\n"
                "Please check your details or try again when new "
                "scholarships are added."
            ),
        }

    prompt = f"""
You are an AI Scholarship Finder Agent.

Student Profile:
Name: {state['name']}
Course: {state['course']}
Percentage: {state['percentage']}
Family Income: {state['income']}
State: {state['state']}
Category: {state['category']}
Year: {state['year']}

Eligible Scholarships:
{state['eligible_scholarships']}

Your task:
- Recommend ONLY the scholarships listed above.
- Present the scholarships in the same order as provided.
- Explain briefly why the student is eligible.

Use this format:

1.
Scholarship Name:
Provider:
Amount:
Deadline:
Application Link:
Eligibility Reason:
Required Documents:

Rules:
- Never mention rejected scholarships.
- Do not add notes or extra comments.
- Include deadline and application link from the eligible scholarship data.
- Do not create new links.
"""

    try:
        print("Calling Groq...")
        response = llm.invoke(prompt)
        print("Groq response received")
        final_response = response.content
    except Exception as e:
        print(e)
        final_response = "AI service unavailable"

    return {
        **state,
        "final_response": final_response,
    }


# ---------------------------------------------------------------------
# Graph wiring (unchanged)
# ---------------------------------------------------------------------

builder = StateGraph(StudentState)

builder.add_node("intake", intake_node)
builder.add_node("eligibility", eligibility_node)
builder.add_node("recommendation", recommendation_node)

builder.set_entry_point("intake")

builder.add_edge("intake", "eligibility")
builder.add_edge("eligibility", "recommendation")
builder.add_edge("recommendation", END)

graph = builder.compile()


# ---------------------------------------------------------------------
# Public helper used by the FastAPI backend
# ---------------------------------------------------------------------

def run_scholarship_agent(student_data: dict) -> dict:
    """
    Invoke the compiled LangGraph graph with a student's details and
    return the final state (which includes 'final_response').

    student_data should contain: name, course, percentage, income,
    state, category, gender, year
    """
    initial_state = {
        "name": student_data.get("name", ""),
        "course": student_data.get("course", ""),
        "percentage": float(student_data.get("percentage", 0)),
        "income": int(student_data.get("income", 0)),
        "state": student_data.get("state", ""),
        "category": student_data.get("category", ""),
        "gender": student_data.get("gender", "any"),
        "year": str(student_data.get("year", "")),
        "eligible_scholarships": "",
        "final_response": "",
    }

    final_state = graph.invoke(initial_state)
    return final_state


if __name__ == "__main__":
    # Local CLI testing mode (same as the original notebook's
    # interactive flow) - run `python scholarship_agent.py`
    result = graph.invoke({})
    print("\n===== Scholarship Recommendation =====")
    print(result["final_response"])
