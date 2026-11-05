# Retrieval, generation and citation evaluation

## What is actually prepared

- `evaluation/datasets/questions.jsonl`: **50 synthetic questions** across five synthetic regulatory-style documents, each with expected `document_filename:physical_page` labels.
- `evaluation/fixtures/build_synthetic_pdfs.py`: reproducibly generates the five PDFs from source code. These PDFs contain **fictional** deadlines/requirements and are **not** real regulations.
- `evaluation/run.py`: uploads fixtures on demand, queries the live `/v1/search` endpoint and records per-question retrieval ranks and measured latency. It **does not** invent results when services are unavailable.
- `evaluation/collect_answers.py`: records actual answers, cited passages, token counts and latency and creates a human-review queue.
- `evaluation/score_manual.py`: aggregates human-annotated answer relevance, faithfulness and citation correctness. No automatic LLM judge masquerades as ground truth.

## Reproduce

```bash
python -m pip install reportlab httpx
python evaluation/fixtures/build_synthetic_pdfs.py
python evaluation/run.py --load --base-url http://localhost:8000
# Confirm 5 documents are ready: GET /v1/documents
python evaluation/run.py --top-k 6 --base-url http://localhost:8000
python evaluation/collect_answers.py --base-url http://localhost:8000
```

This writes **actual** results to ignored `evaluation/reports/retrieval-actual.json`. Run with the exact model names, document hashes, chunk sizes, database revision, CPU/GPU details, question set and local time to compare experiments fairly. Test cold and warm latencies separately; the default script reports observed wall time (including local query embedding) under its actual conditions.

## Retrieval metrics

For each question, relevance is defined at document + physical PDF page level rather than a particular chunk ID. A source page can appear multiple times in overlapping chunks; duplicate page hits are counted as occupied ranks. This makes precision conservative and discourages redundant retrieval results.

- **Precision@K** = relevant retrieved ranks among first K / K.
- **Recall@K** = distinct relevant page labels retrieved among first K / all annotated relevant pages.
- **MRR** = mean reciprocal rank of the first relevant item (0 if none).
- **Latency** = client-observed milliseconds for `/v1/search`, including Ollama embedding.

The initial 50 questions only cover factual/lookup and multi-source cases and do **not** adequately validate unanswerable queries, adversarial injection, multilingual extraction or changing regulations. Expand dataset to at least 50 manually reviewed questions before advertising portfolio-level quality.

## Answer-level evaluation (manual independent review)

For every annotated query, run the answer endpoint and independently grade:

- `answer_relevance` (1 if it actually answers the question, else 0).
- `faithfulness` (1 if every material claim can be supported by the cited source excerpts, else 0).
- `citation_correctness` (1 if each cited page/excerpt exists and supports the assertion, else 0).

Use JSONL with IDs and the three integer fields, one line per evaluated answer. `python evaluation/score_manual.py path/to/annotations.jsonl` prints measured averages. Keep annotations out of version control if they include private content. **Do not report any answer-quality metrics until answers have been generated and independently annotated.**

## Tokens and cost

`query_runs` stores provider-reported input and output tokens when Ollama supplies usage counts. Missing usage values remain `null`. The local-only provider incurs **₹0 third-party LLM/API fees**. Electricity, hardware and time are excluded; no speculative currency conversion is used. The answer collection script aggregates provider-reported token counts and per-answer latency. It does not estimate electricity costs.

## Proposed benchmark extensions

Run keyword-only, vector-only, hybrid and cross-encoder reranked experiments with the same fixture corpus and gold labels; record versions and compare Recall@6, MRR and p50/p95 latency. This is future experimental work. The source tree currently implements **hybrid RRF + deterministic lexical rerank only**. Add abstention and prompt-injection adversarial data, and perform human citation audits.

## Latest measured results

**Not yet measured:** execution requires Ollama and PostgreSQL services that were not available in the code-authoring environment. No fabricated numeric scores are published.
