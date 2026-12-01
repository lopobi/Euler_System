"""Euler System API. Run: uvicorn main:app --reload"""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import ai
import solver

app = FastAPI(title="Euler System")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


class Question(BaseModel):
    question: str
    level: str = "student"  # beginner | student | expert


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_enabled": ai.enabled()}


@app.post("/api/solve")
def solve(q: Question):
    text = q.question.strip()
    if not text:
        raise HTTPException(400, "Question is empty")

    # 1. Concept questions -> explanation mode
    if solver.is_concept_question(text):
        if not ai.enabled():
            raise HTTPException(503, "Add AI_API_KEY to backend/.env to enable explanations (see .env.example)")
        try:
            return {"mode": "explain", **ai.explain_concept(text, q.level)}
        except Exception as e:
            raise HTTPException(502, f"AI error: {e}")

    # 2. Compute the exact answer with SymPy
    try:
        comp = solver.compute(text)
    except Exception as e:
        raise HTTPException(
            422,
            f"Couldn't read that maths ({e}). Try e.g. 'solve x^2 - 5x + 6 = 0', "
            "'differentiate sin(x)*x^2', 'integrate x^2 from 0 to 3', 'limit sin(x)/x as x->0'.",
        )

    response = {
        "mode": "solve",
        "operation": comp["operation"],
        "input_latex": comp["input_latex"],
        "answer_latex": comp["result_latex"],
        "verified": True,
        "steps": solver.basic_steps(comp),
        "intuition": None,
    }

    # 3. Ask AI for teaching steps, then verify its answer against SymPy
    if ai.enabled():
        try:
            out = ai.solve_steps(text, q.level)
            if not solver.answers_match(out.get("final_answer", ""), comp):
                out = ai.solve_steps(text, q.level, hint=comp["result_str"])  # retry, guided
            response["steps"] = out.get("steps", response["steps"])
            response["intuition"] = out.get("intuition")
            response["ai_agreed"] = solver.answers_match(out.get("final_answer", ""), comp)
        except Exception as e:
            response["ai_error"] = str(e)

    return response


# Serve the frontend at http://127.0.0.1:8000
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html")
