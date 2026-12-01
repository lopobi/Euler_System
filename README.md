# Euler System — MVP

AI maths solver + explainer. SymPy computes and verifies every answer; Claude writes the teaching steps and explanations.

```
euler-system/
├── backend/
│   ├── main.py          # FastAPI server + API routes
│   ├── solver.py        # SymPy: parse, solve, verify
│   ├── ai.py            # Claude: steps + concept explanations
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── index.html
    ├── style.css
    └── app.js           # calls the API, renders LaTeX with KaTeX
```

## Run it (VS Code)

1. Open the `euler-system` folder in VS Code → Terminal → New Terminal.
2. Create a virtual environment and install packages:
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate        # Windows
   # source venv/bin/activate   # Mac/Linux
   pip install -r requirements.txt
   ```
3. Add a free AI key: copy `.env.example` to `.env` and follow one option inside (Gemini, Groq, or offline Ollama).
   (Without a key the solver still works — you just get short steps and no concept explanations.)
4. Start the server:
   ```bash
   uvicorn main:app --reload
   ```
5. Open http://127.0.0.1:8000

API docs (auto-generated): http://127.0.0.1:8000/docs

## What you can type

| Type | Example |
|---|---|
| Equations | `solve x^2 - 5x + 6 = 0`, `2x + 3 = 11` |
| Derivatives | `differentiate x^2*sin(x)` |
| Integrals | `integrate e^x*cos(x)`, `integrate x^2 from 0 to 3` |
| Limits | `limit sin(x)/x as x->0`, `limit (1+1/x)^x as x->oo` |
| Algebra | `factor x^3 - 8`, `expand (x+2)^3`, `simplify (x^2-1)/(x-1)` |
| Concepts | `explain eigenvalues`, `what is a Fourier series` |

## How it works

1. `explain / what is / why…` → concept mode: intuition, analogy, formal definition, worked example, prerequisites, practice question.
2. Otherwise SymPy computes the exact answer.
3. Claude writes step-by-step reasoning; its final answer is checked against SymPy. If it's wrong, Claude is re-asked with the correct answer so the steps match.
