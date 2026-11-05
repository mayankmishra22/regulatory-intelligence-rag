"""Run actual local LLM answers for independent faithfulness/citation annotation.

This does not judge faithfulness automatically. Output stays in ignored reports/.
"""
import argparse
import json
import statistics
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent


def summarize(samples: list[dict]) -> dict:
    latency = sorted(sample["wall_latency_ms"] for sample in samples)
    return {
        "queries": len(samples),
        "llm_billed_cost_inr": 0,
        "billing_note": "Ollama local inference only; excludes hardware and energy costs",
        "mean_wall_latency_ms": round(statistics.mean(latency), 2) if latency else None,
        "p50_latency_ms": round(statistics.median(latency), 2) if latency else None,
        "p95_latency_ms": round(latency[min(len(latency) - 1, int(0.95 * len(latency)))], 2) if latency else None,
        "input_tokens_reported": sum(s["input_tokens"] or 0 for s in samples),
        "output_tokens_reported": sum(s["output_tokens"] or 0 for s in samples),
        "missing_usage_count": sum(s["input_tokens"] is None or s["output_tokens"] is None for s in samples),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    questions = [json.loads(line) for line in (ROOT / "datasets/questions.jsonl").read_text().splitlines()]
    output = []
    with httpx.Client(base_url=args.base_url, timeout=240.0) as client:
        docs = client.get("/v1/documents")
        docs.raise_for_status()
        filenames = {doc["id"]: doc["filename"] for doc in docs.json()}
        for example in questions:
            conversation = client.post("/v1/conversations", json={})
            conversation.raise_for_status()
            identifier = conversation.json()["id"]
            start = time.perf_counter()
            response = client.post(f"/v1/conversations/{identifier}/messages",
                                   json={"question": example["question"]})
            response.raise_for_status()
            answer = response.json()
            labels = [f"{filenames.get(c['document_id'], 'unknown')}:{c['page_number']}" for c in answer["citations"]]
            output.append({
                "id": example["id"], "question": example["question"],
                "expected_sources": example["expected_sources"],
                "answer": answer["answer"], "cited_sources": labels,
                "cited_excerpts": [c["excerpt"] for c in answer["citations"]],
                "insufficient_evidence": answer["insufficient_evidence"],
                "retrieval_ms": answer["retrieval_ms"],
                "generation_ms": answer["generation_ms"],
                "wall_latency_ms": round((time.perf_counter() - start) * 1000, 1),
                "input_tokens": answer["input_tokens"],
                "output_tokens": answer["output_tokens"],
                "answer_relevance": None, "faithfulness": None, "citation_correctness": None,
            })
            print("Collected", example["id"])
    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "answers-for-review.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in output)
    )
    summary = summarize(output)
    (reports / "answer-run-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print("Review answer fields independently, replacing null with binary 0/1 annotations.")


if __name__ == "__main__":
    main()
