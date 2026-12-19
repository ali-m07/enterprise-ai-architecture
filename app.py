"""Evidence-first retrieval over a small, public handbook."""
import json
import os
import re
from pathlib import Path

import httpx
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Handbook • Enterprise AI Architecture")
DOCS = json.loads(Path(__file__).with_name("handbook.json").read_text())
STOP = set("how do i a an is the to for can we my what when should are of in on and does it where".split())


class Query(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP


def retrieve(question):
    words = terms(question)
    hits = []
    for doc in DOCS:
        matched = words & terms(doc["title"] + " " + doc["text"])
        if matched:
            hits.append((len(matched), doc))
    return sorted(hits, key=lambda hit: -hit[0])[:3]


def generate(question, source):
    response = httpx.post(
        os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/generate",
        json={
            "model": os.environ["OLLAMA_MODEL"],
            "stream": False,
            "format": "json",
            "system": "Answer only from the provided passage. Return JSON with answer and a verbatim supporting quote. If unsupported return {}.",
            "prompt": json.dumps({"question": question, "passage": source}),
            "options": {"temperature": 0, "num_predict": 256},
        },
        timeout=30,
    )
    response.raise_for_status()
    return json.loads(response.json()["response"])


@app.get("/health")
def health():
    return {"documents": len(DOCS)}


@app.post("/ask")
def ask(query: Query):
    hits = retrieve(query.question)
    review = {"status": "review", "sources": [doc for _, doc in hits]}
    if not hits or hits[0][0] < max(2, len(terms(query.question)) * 0.6):
        return dict(review, reason="insufficient_overlap")
    score, doc = hits[0]
    if len(hits) > 1 and score == hits[1][0]:
        return dict(review, reason="ambiguous")
    if not os.getenv("OLLAMA_MODEL"):
        return {"status": "excerpt", "answer": doc["text"], "sources": [doc]}
    try:
        result = generate(query.question, doc["text"])
        answer, quote = result["answer"], result["quote"]
        if (isinstance(answer, str) and answer.strip() and isinstance(quote, str)
                and len(quote.strip()) >= 12 and quote in doc["text"]):
            return {"status": "draft", "answer": answer, "quote": quote, "sources": [doc]}
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        pass
    return dict(review, reason="generation_failed_or_unverified")
