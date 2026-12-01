"""SymPy engine: parses the question, computes the exact answer, and verifies AI answers."""
import re
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
)

TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
x, y, z, t = sp.symbols("x y z t")
LOCALS = {"x": x, "y": y, "z": z, "t": t, "e": sp.E, "pi": sp.pi, "ln": sp.log, "oo": sp.oo}

# Order matters: first match wins
PATTERNS = [
    ("differentiate", r"^(differentiate|derivative of|find the derivative of|d/dx)\s*:?\s*"),
    ("integrate", r"^(integrate|integral of|find the integral of)\s*:?\s*"),
    ("limit", r"^(limit of|limit|lim)\s*:?\s*"),
    ("factor", r"^(factorise|factorize|factor)\s*:?\s*"),
    ("expand", r"^expand\s*:?\s*"),
    ("simplify", r"^simplify\s*:?\s*"),
    ("solve", r"^(solve for \w+|solve|find the roots of|roots of)\s*:?\s*"),
]

CONCEPT_WORDS = ("explain", "what is", "what are", "why", "how does", "how do", "define", "describe", "prove")


def is_concept_question(q: str) -> bool:
    return q.strip().lower().startswith(CONCEPT_WORDS)


def parse(text: str):
    text = text.strip().replace("infinity", "oo").replace("∞", "oo")
    return parse_expr(text, transformations=TRANSFORMS, local_dict=LOCALS)


def _main_var(expr):
    syms = sorted(expr.free_symbols, key=lambda s: s.name)
    if x in syms or not syms:
        return x
    return syms[0]


def detect(question: str):
    q = question.strip().rstrip("?.")
    low = q.lower()
    for op, pat in PATTERNS:
        m = re.match(pat, low)
        if m:
            return op, q[m.end():].strip()
    if "=" in q:
        return "solve", q
    return "simplify", q


def compute(question: str) -> dict:
    op, body = detect(question)
    if not body:
        raise ValueError("No expression found")

    if op == "solve":
        if "=" in body:
            left, right = body.split("=", 1)
            expr = parse(left) - parse(right)
            input_latex = f"{sp.latex(parse(left))} = {sp.latex(parse(right))}"
        else:
            expr = parse(body)
            input_latex = f"{sp.latex(expr)} = 0"
        var = _main_var(expr)
        result = sp.solve(expr, var)
        result_latex = ", ".join(f"{sp.latex(var)} = {sp.latex(r)}" for r in result) or r"\text{No solution}"
        result_str = ", ".join(str(r) for r in result)

    elif op == "limit":
        m = re.search(r"(?:as\s+)?([a-z])\s*(?:->|→|approaches)\s*(.+)$", body)
        if not m:
            raise ValueError("Use the form: limit sin(x)/x as x->0")
        var = sp.Symbol(m.group(1))
        point = parse(m.group(2))
        expr = parse(re.sub(r"\s*as\s*$", "", body[: m.start()].strip()))
        result = sp.limit(expr, var, point)
        input_latex = rf"\lim_{{{sp.latex(var)} \to {sp.latex(point)}}} {sp.latex(expr)}"
        result_latex, result_str = sp.latex(result), str(result)

    elif op == "integrate":
        m = re.search(r"\s+from\s+(.+?)\s+to\s+(.+)$", body)
        if m:
            expr = parse(body[: m.start()])
            var = _main_var(expr)
            a, b = parse(m.group(1)), parse(m.group(2))
            result = sp.integrate(expr, (var, a, b))
            input_latex = rf"\int_{{{sp.latex(a)}}}^{{{sp.latex(b)}}} {sp.latex(expr)}\,d{sp.latex(var)}"
            op = "definite_integral"
        else:
            expr = parse(body)
            var = _main_var(expr)
            result = sp.integrate(expr, var)
            input_latex = rf"\int {sp.latex(expr)}\,d{sp.latex(var)}"
        result_latex = sp.latex(result) + (" + C" if op == "integrate" else "")
        result_str = str(result)

    else:
        expr = parse(body)
        var = _main_var(expr)
        if op == "differentiate":
            result = sp.diff(expr, var)
            input_latex = rf"\frac{{d}}{{d{sp.latex(var)}}}\left({sp.latex(expr)}\right)"
        else:
            result = {"factor": sp.factor, "expand": sp.expand, "simplify": sp.simplify}[op](expr)
            input_latex = sp.latex(expr)
        result_latex, result_str = sp.latex(result), str(result)

    return {
        "operation": op,
        "var": var,
        "result": result,
        "input_latex": input_latex,
        "result_latex": result_latex,
        "result_str": result_str,
    }


def answers_match(ai_answer: str, comp: dict) -> bool:
    """True if the AI's answer is mathematically equal to SymPy's."""
    if not ai_answer:
        return False
    try:
        result, op = comp["result"], comp["operation"]
        if op == "solve":
            cleaned = re.sub(r"[a-z]\s*=", "", ai_answer.strip().strip("[]{}()"))
            parts = [parse(p) for p in cleaned.split(",") if p.strip()]
            if len(parts) != len(result):
                return False
            return all(any(sp.simplify(p - r) == 0 for r in result) for p in parts)
        cand = parse(ai_answer.replace("+ C", "").replace("+C", ""))
        if op == "integrate":  # antiderivatives may differ by a constant
            return sp.simplify(sp.diff(cand - result, comp["var"])) == 0
        return sp.simplify(cand - result) == 0
    except Exception:
        return False


def basic_steps(comp: dict) -> list:
    """Fallback steps when no AI key is configured."""
    names = {
        "solve": "Solve the equation",
        "differentiate": "Differentiate",
        "integrate": "Integrate",
        "definite_integral": "Evaluate the definite integral",
        "limit": "Evaluate the limit",
        "factor": "Factorise",
        "expand": "Expand",
        "simplify": "Simplify",
    }
    return [
        {"title": "Write the problem", "explanation": "Rewrite the question in standard notation.", "latex": comp["input_latex"]},
        {"title": names[comp["operation"]], "explanation": "Apply the rule exactly using the symbolic engine.", "latex": comp["result_latex"]},
    ]
