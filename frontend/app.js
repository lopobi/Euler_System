const API = ""; // same server; set to "http://127.0.0.1:8000" if you host the frontend elsewhere
const $ = (id) => document.getElementById(id);
const result = $("result");

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function tex(latex, display = true) {
  if (!latex) return "";
  try { return katex.renderToString(latex, { displayMode: display, throwOnError: false }); }
  catch { return `<code>${esc(latex)}</code>`; }
}

function renderSolve(d) {
  const verified = d.ai_agreed === false
    ? `<span class="badge warn">Answer verified by SymPy (AI steps were corrected)</span>`
    : `<span class="badge ok">✓ Answer verified by SymPy</span>`;

  const steps = (d.steps || []).map((s, i) => `
    <div class="step">
      <strong>${i + 1}. ${esc(s.title || "")}</strong>
      <div>${esc(s.explanation || "")}</div>
      <div class="math">${tex(s.latex)}</div>
    </div>`).join("");

  result.innerHTML = `
    <div class="card">
      <div class="label">Problem</div>
      <div class="math">${tex(d.input_latex)}</div>
      <div class="label">Answer</div>
      <div class="math answer">${tex(d.answer_latex)}</div>
      ${verified}
    </div>
    ${d.intuition ? `<div class="card"><h2>💡 The big idea</h2><p>${esc(d.intuition)}</p></div>` : ""}
    <div class="card"><h2>Step by step</h2>${steps}
      ${d.ai_error ? `<p class="error">AI unavailable: ${esc(d.ai_error)}</p>` : ""}
    </div>`;
}

function renderExplain(d) {
  const ex = d.example || {};
  const exSteps = (ex.steps || []).map((s) => `
    <div class="step"><div>${esc(s.explanation)}</div><div class="math">${tex(s.latex)}</div></div>`).join("");
  const prereq = (d.prerequisites || []).map((p) => `<li>${esc(p)}</li>`).join("");

  result.innerHTML = `
    <div class="card"><div class="label">Concept</div><h2>${esc(d.title)}</h2><p>${esc(d.intuition)}</p></div>
    <div class="card"><h2>🧠 Think of it like this</h2><p>${esc(d.analogy)}</p></div>
    <div class="card"><h2>📐 Formal definition</h2><div class="math">${tex(d.formal)}</div></div>
    <div class="card"><h2>✏️ Worked example</h2><p>${esc(ex.problem)}</p>${exSteps}</div>
    ${prereq ? `<div class="card"><h2>📚 Learn these first</h2><ul>${prereq}</ul></div>` : ""}
    <div class="card"><h2>🎯 Try it yourself</h2><p>${esc(d.practice)}</p></div>`;
}

async function ask(question) {
  result.innerHTML = `<p class="loading">Euler is thinking…</p>`;
  try {
    const res = await fetch(`${API}/api/solve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, level: $("level").value }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed");
    data.mode === "explain" ? renderExplain(data) : renderSolve(data);
  } catch (e) {
    result.innerHTML = `<div class="card error">${esc(e.message)}</div>`;
  }
}

$("ask").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = $("question").value.trim();
  if (q) ask(q);
});

document.querySelectorAll("#examples button").forEach((b) =>
  b.addEventListener("click", () => { $("question").value = b.textContent; ask(b.textContent); })
);
