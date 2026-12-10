# AI activation boundary

Current state: the local analytical workflow can choose a bounded validated plan, ask for missing definitions, execute registered tools, retrieve relevant knowledge, and return structured computed facts. It produces no model interpretation. `GET /ai/status` reports that calls are disabled even if local environment variables exist. Uploaded source rows are never sent to a provider. `backend/app/ai_provider.py` defines the server-only adapter boundary; `backend/app/runtime_instructions.py` holds runtime model guidance separately from Codex instructions.

Before activation:

1. Confirm the supported **Lovable gateway** endpoint, authentication header, model identifier, request/response schema, tool-call format, usage fields, and timeout behavior from official project or Lovable documentation. An official contract was not available in the sources inspected for this session; do not guess it.
2. Decide which computed aggregates, labels, and metadata may leave the local service. Treat group names as potentially identifying. Require explicit product privacy rules and user authorization before external transmission.
3. Provision `LOVABLE_API_KEY` in Lovable-managed server Secrets and select `ANALYST_AI_MODEL` server-side. Never add either value to browser code or Git.
4. Implement a single server-side gateway adapter behind `AnalysisProvider`. Reuse `ProviderRequest`, `build_private_context`, `complete_with_provider`, and `validate_provider_reply`. A timeout, bounded context, usage fields, and evidence reference validation already exist; wire a model/tool iteration cap, request/response transport, and safe errors according to the verified gateway contract. Keep numerical calculations in the deterministic tool registry.
5. Use test doubles for missing credentials, timeout, malformed tool calls, prompt injection in uploaded cells, unsupported columns, usage accounting, and evidence-grounded output. Then run one explicitly authorized live smoke test with a nonprivate fixture.
6. Enable the AI interface only after the adapter and privacy review pass. Authentication, per-user dataset isolation, rate limits, retention, and deployment review are required before public trainee access.

Local startup: `& .\scripts\dev.ps1` from the repository root, or separate terminals for `& .\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` and `bun run dev --host 127.0.0.1`. The script creates `.env.local` from `.env.example` if absent. Model activation is not achieved by setting a key alone.
