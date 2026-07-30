"use client";

import { useState, useRef } from "react";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND_URL;

const AGENT_LABELS = {
  supervisor: "🧭 Supervisor",
  retriever: "📄 Retriever",
  web: "🌐 Web",
  data: "🗄️ Data (SQL)",
  code: "🐍 Code",
  generate: "✍️ Drafting answer",
  critic: "🔎 Critic",
};

function labelFor(step) {
  if (!step) return step;
  const base = step.split("(")[0].split("→")[0];
  return AGENT_LABELS[base] || step;
}

export default function Home() {
  const [question, setQuestion] = useState(
    "How many customers have churned in APAC, and why?"
  );
  const [steps, setSteps] = useState([]);
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [sources, setSources] = useState({ sql: null, code: null });
  const esRef = useRef(null);

  function ask() {
    if (!question.trim() || loading) return;
    setSteps([]);
    setAnswer("");
    setSources({ sql: null, code: null });
    setLoading(true);

    const url = `${BACKEND}/ask/stream?question=${encodeURIComponent(question)}`;
    const es = new EventSource(url);
    esRef.current = es;

    es.addEventListener("step", (e) => {
      const data = JSON.parse(e.data);
      setSteps(data.steps || []);
    });

    es.addEventListener("final", (e) => {
      const data = JSON.parse(e.data);
      setAnswer(data.answer || "");
      setSources({ sql: data.sql_result, code: data.code_result });
      setLoading(false);
      es.close();
    });

    es.onerror = () => {
      setLoading(false);
      es.close();
    };
  }

  return (
    <main style={{ maxWidth: 760, margin: "0 auto", padding: "32px 20px" }}>
      <h1 style={{ fontSize: "1.6rem", marginBottom: 4 }}>Multi-Agent AI Analyst</h1>
      <p style={{ color: "#5b6b82", marginTop: 0 }}>
        Watch the supervisor delegate to specialists, and the critic verify the answer, live.
      </p>

      <div style={{ display: "flex", gap: 8, margin: "20px 0" }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask()}
          placeholder="Ask a question…"
          style={{
            flex: 1,
            padding: "10px 12px",
            borderRadius: 8,
            border: "1px solid #d7deea",
            fontSize: "1rem",
          }}
        />
        <button
          onClick={ask}
          disabled={loading}
          style={{
            padding: "10px 18px",
            borderRadius: 8,
            border: "none",
            background: loading ? "#9aa5b8" : "#4f46e5",
            color: "white",
            fontWeight: 700,
            cursor: loading ? "default" : "pointer",
          }}
        >
          {loading ? "Working…" : "Ask"}
        </button>
      </div>

      {steps.length > 0 && (
        <div
          style={{
            background: "#f6f8fc",
            border: "1px solid #e2e8f2",
            borderRadius: 12,
            padding: 16,
            marginBottom: 20,
          }}
        >
          <div style={{ fontWeight: 800, marginBottom: 8, color: "#1f2a44" }}>Live trace</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {steps.map((s, i) => (
              <span
                key={i}
                style={{
                  background: "white",
                  border: "1px solid #cfe0fb",
                  borderRadius: 20,
                  padding: "4px 12px",
                  fontSize: "0.85rem",
                }}
              >
                {labelFor(s)}
              </span>
            ))}
          </div>
        </div>
      )}

      {answer && (
        <div
          style={{
            background: "white",
            border: "1px solid #e2e8f2",
            borderRadius: 12,
            padding: 18,
            whiteSpace: "pre-wrap",
            lineHeight: 1.6,
          }}
        >
          <div style={{ fontWeight: 800, marginBottom: 6, color: "#1f2a44" }}>Answer</div>
          {answer}
        </div>
      )}

      {(sources.sql || sources.code) && (
        <div style={{ marginTop: 16, fontSize: "0.85rem", color: "#5b6b82" }}>
          {sources.sql && <div><b>SQL evidence:</b> {sources.sql}</div>}
          {sources.code && <div><b>Code evidence:</b> {sources.code}</div>}
        </div>
      )}
    </main>
  );
}
