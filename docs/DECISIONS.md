# Decisions

- 2026-12-10: Preserve the Lovable-connected frontend, Bun package manager, and independent FastAPI backend. Keep research outside the repo.
- 2026-12-10: Build the first MVP without AI credentials, a database, or public deployment. Use local generated-ID storage and controlled operations; no fake analysis. This implements the product owner's new authorization for real data features while retaining the older rule's ban on mock metrics.
- 2026-12-10: Use pandas/openpyxl for bounded ingestion and existing Recharts for visualization. Add DuckDB or SciPy only for a demonstrated workload.
- 2026-12-10: Store original uploads under generated UUIDs in ignored `backend/.data`; the browser keeps only the active ID in session storage. This is a local single-user workflow, not a deployment design.
- 2026-12-10: Keep blank source rows within data, preserve leading-zero codes as text, and expose unnamed headers as display aliases with warnings. The raw preview shows unrounded parsed values; calculations use bounded, finite numeric inputs.
- 2026-12-10: The AI provider contract receives computed evidence, not full files. No provider is configured, so the chat action stays disabled.
- 2026-12-10: Lovable reviewed and the owner approved direct Gemini API calls exclusively from the existing Python backend. This supersedes the earlier Lovable AI Gateway requirement. Use the official `google-genai` SDK, `GEMINI_API_KEY` and configurable `ANALYST_AI_MODEL` server-side, per-request consent, redacted bounded context, one model-selected read-only tool at most, and deterministic fallback. `gemini-3.8-flash` is the stable documented default, subject to account access and a live test. No cloud or Edge Function dependency was added.
