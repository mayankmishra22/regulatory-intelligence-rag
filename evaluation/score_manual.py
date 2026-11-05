"""Aggregate independent human annotations for groundedness and citation validity.

Annotation JSONL requires: {"id":"Q01","answer_relevance": 0|1,
"faithfulness": 0|1, "citation_correctness": 0|1}.
Only scores observed annotations; no fabricated automatic judge values.
"""
import argparse
import json
from pathlib import Path

from metrics import mean


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("annotations", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.annotations.read_text().splitlines() if line.strip()]
    for row in rows:
        for key in ("answer_relevance", "faithfulness", "citation_correctness"):
            if row.get(key) not in (0, 1, False, True):
                raise ValueError(f"{row.get('id')} missing binary human annotation {key}")
    print(json.dumps({"annotated_answers": len(rows), **{
        key: mean(row[key] for row in rows)
        for key in ("answer_relevance", "faithfulness", "citation_correctness")
    }}, indent=2))


if __name__ == "__main__":
    main()
