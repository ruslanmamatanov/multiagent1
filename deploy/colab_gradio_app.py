"""
F14 — Easiest deployment path: no server, no card.

Run this cell-by-cell in Google Colab (after `pip install`-ing backend/requirements.txt
plus gradio, and uploading/cloning the `backend/` folder so `app/` is importable).
It launches a public Gradio link that's live for ~72h — good enough for a capstone demo.

    !pip install -r backend/requirements.txt gradio
    # put your keys in backend/.env or set them as Colab secrets, then:
    %cd backend
    !python data/make_db.py
    !python -m app.ingestion
    !python ../deploy/colab_gradio_app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import gradio as gr
from app.graph import ask


def run(question: str):
    result = ask(question)
    trace = " → ".join(result["steps"])
    return result["answer"], trace


demo = gr.Interface(
    fn=run,
    inputs=gr.Textbox(label="Question", placeholder="How many customers churned in APAC, and why?"),
    outputs=[gr.Textbox(label="Answer"), gr.Textbox(label="Agent trace")],
    title="Multi-Agent AI Analyst",
    description="Supervisor routes to retriever / web / data(SQL) / code specialists; a critic verifies the answer.",
)

if __name__ == "__main__":
    demo.launch(share=True)  # share=True gives the public link, free, no card
