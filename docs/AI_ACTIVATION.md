# AI activation boundary

Current state: the local analytical workflow executes validated tools and retrieves relevant knowledge. It produces no model interpretation. `GET /ai/status` reports that calls are disabled even if local environment variables exist. Uploaded source rows are never sent to a provider.

Before activation:

1. Confirm the supported **Lovable gateway** endpoint, authentication header, model identifier, request/response schema, tool-call format, usage fields, and timeout behavior from official project or Lovable documentation. An official contract was not available in the sources inspected for this session; do not guess it.
2. Decide which computed aggregates, labels, and metadata may leave the local service. Treat group names as potentially identifying. Require explicit product privacy rules and user authorization before external transmission.
3. Provision `LOVABLE_API_KEY` in Lovable-managed server Secrets and select `ANALYST_AI_MODEL` server-side. Never add either value to browser code or Git.
4. Implement a single server-side gateway adapter behind `AnalysisProvider`. Enforce request timeout, model/tool iteration cap, bounded context, response validation, token/usage logging when provided, and safe errors. Keep numerical calculations in the deterministic tool registry.
5. Use test doubles for missing credentials, timeout, malformed tool calls, prompt injection in uploaded cells, unsupported columns, usage accounting, and evidence-grounded output. Then run one explicitly authorized live smoke test with a nonprivate fixture.
6. Enable the AI interface only after the adapter and privacy review pass. Authentication, per-user dataset isolation, rate limits, retention, and deployment review are required before public trainee access.

Local startup remains the two commands in `README.md`. Model activation is not achieved by setting a key alone.
