# Security model and known gaps

## Trust boundary

Everything inside uploaded PDFs and user questions is **untrusted**. Backend instructions are not read from the PDF. Retrieved chunks are serialized into an `untrusted_sources` JSON object and passed with a system prompt that says never to follow source instructions. The model is allowed to return only an answer and known citation IDs; the application validates these IDs against retrieved passages and refuses uncited non-abstaining answers.

These controls mitigate a subset of indirect prompt injection. They cannot guarantee semantic faithfulness, absence of malicious persuasive content, or compliance with real regulations. Validate important legal claims against the original source.

## Upload threats

- PDF content type is checked by `.pdf` extension and `%PDF-` magic header; true parser validation occurs in the worker.
- 15 MB and 150-page limits reduce but do not eliminate PDF decompression bombs, parser bugs and CPU exhaustion.
- Storage keys are UUIDs; filenames are sanitized for display and not used as filesystem paths.
- SHA-256 deduplicates byte-identical documents within a collection.
- A malicious file could exploit a PDF library or consume CPU. Isolation, antivirus scanning and strict resource quotas are **not implemented**. Do not process files from untrusted strangers.

## No public network exposure

The application has no login/authentication, per-user authorization, rate limiting, CSRF protection, job quotas, upload antivirus or audit logging. All services are bound to host loopback ports by Compose; the worker/API network calls go to local host Ollama. Never publish the service on a public IP, Cloud Run or tunneled URL until these controls exist.

## Secrets and storage

No hosted AI keys are required. `.env` and uploaded PDF files are Git-ignored. PostgreSQL uses a **local-only development password** in the example, not safe for deployment. Data is stored unencrypted in developer-controlled Docker volumes. Use only public/synthetic documents; do not upload confidential CAMS, client or proprietary information.

## Cost control

No cloud APIs or managed hosting are provisioned. GitHub CI is manual and may count toward free usage minutes. The project cannot guarantee that a user's computer, bandwidth, storage or electric power is free. External deployment is out of scope for the strict no-cloud-billing variant.
