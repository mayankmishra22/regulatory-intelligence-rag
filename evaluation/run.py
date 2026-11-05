"""Reproducible end-to-end retrieval benchmark. Requires a running stack.

Usage:
 python evaluation/fixtures/build_synthetic_pdfs.py
 python evaluation/run.py --load --base-url http://localhost:8000
 python evaluation/run.py --base-url http://localhost:8000 --top-k 6

Evaluation output is written only after actual API calls return successfully.
"""
import argparse
import json
import statistics
import time
from pathlib import Path

import httpx

from metrics import mean, precision_at_k, recall_at_k, reciprocal_rank

ROOT = Path(__file__).resolve().parent


def load(client: httpx.Client) -> None:
    for path in sorted((ROOT / "fixtures").glob("synthetic-*.pdf")):
        with path.open("rb") as file:
            response = client.post("/v1/documents", files={"file": (path.name, file, "application/pdf")})
            response.raise_for_status()
            print(f"Uploaded {path.name}: {response.json()['status']}")
    print("Wait for documents to show status=ready before running the benchmark.")


def evaluate(client: httpx.Client, top_k: int) -> dict:
    rows = [json.loads(line) for line in (ROOT / "datasets/questions.jsonl").read_text().splitlines()]
    docs = client.get("/v1/documents")
    docs.raise_for_status()
    ready = {doc["filename"]: doc for doc in docs.json() if doc["status"] == "ready"}
    filenames = {doc["id"]: doc["filename"] for doc in docs.json()}
    needed = {ref.rsplit(":", 1)[0] for row in rows for ref in row["expected_sources"]}
    if not needed.issubset(ready):
        raise RuntimeError(f"Synthetic documents not ready: {sorted(needed - set(ready))}")
    results = []
    for row in rows:
        started = time.perf_counter()
        response = client.post("/v1/search", json={"question": row["question"], "top_k": top_k})
        response.raise_for_status()
        latency = (time.perf_counter() - started) * 1000
        passages = response.json()["passages"]
        predicted = [f"{filenames.get(p['document_id'], 'unknown')}:{p['page_number']}" for p in passages]
        expected = set(row["expected_sources"])
        results.append({
            "id": row["id"], "question": row["question"], "expected": sorted(expected),
            "retrieved": predicted, "precision_at_k": precision_at_k(predicted, expected, top_k),
            "recall_at_k": recall_at_k(predicted, expected, top_k),
            "reciprocal_rank": reciprocal_rank(predicted, expected), "latency_ms": round(latency, 1),
        })
    summary = {
        "method": "hybrid-rrf-with-lexical-rerank, passage relevance defined by document/page",
        "dataset_size": len(rows), "top_k": top_k,
        "precision_at_k": mean(row["precision_at_k"] for row in results),
        "recall_at_k": mean(row["recall_at_k"] for row in results),
        "mrr": mean(row["reciprocal_rank"] for row in results),
        "mean_latency_ms": mean(row["latency_ms"] for row in results),
        "median_latency_ms": statistics.median(row["latency_ms"] for row in results),
        "notes": "Precision denominator is K; duplicates on one page are treated as distinct ranks. All billing remains local.",
    }
    return {"summary": summary, "questions": results}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--top-k", type=int, default=6)
    parser.add_argument("--load", action="store_true")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url, timeout=200.0) as client:
        if args.load:
            load(client)
            return
        output = evaluate(client, args.top_k)
    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    destination = reports / "retrieval-actual.json"
    destination.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output["summary"], indent=2))
    print(f"Actual measurements saved to {destination}")


if __name__ == "__main__":
    main()
