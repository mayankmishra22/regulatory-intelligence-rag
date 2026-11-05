"""Deterministic offline evaluation-harness wiring test (not a benchmark score)."""
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "evaluation"))

from run import ROOT, evaluate  # noqa: E402


def test_runner_uses_stable_filename_page_labels():
    gold = [json.loads(line) for line in (ROOT / "datasets/questions.jsonl").read_text().splitlines()]
    names = {ref.rsplit(":", 1)[0] for item in gold for ref in item["expected_sources"]}
    identifiers = {filename: f"doc-{n}" for n, filename in enumerate(sorted(names))}
    by_question = {item["question"]: item for item in gold}

    def handler(request: httpx.Request):
        if request.url.path == "/v1/documents":
            return httpx.Response(200, json=[
                {"id": doc_id, "filename": filename, "title": "Different extracted title", "status": "ready"}
                for filename, doc_id in identifiers.items()
            ])
        query = json.loads(request.content)["question"]
        example = by_question[query]
        target_file, target_page = example["expected_sources"][0].rsplit(":", 1)
        return httpx.Response(200, json={"passages": [{
            "document_id": identifiers[target_file], "document_title": "Different extracted title",
            "page_number": int(target_page), "content": "test source", "score": 0.02,
        }]})

    with httpx.Client(transport=httpx.MockTransport(handler), base_url="http://local") as client:
        results = evaluate(client, top_k=6)
    assert results["summary"]["dataset_size"] == 50
    assert results["summary"]["mrr"] == 1
    assert results["questions"][0]["retrieved"][0] == "synthetic-complaints-2025.pdf:1"
