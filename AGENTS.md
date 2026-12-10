<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI integration.** The project owner has approved direct Gemini calls from
  the independent Python backend. Keep `GEMINI_API_KEY` server-side and require
  per-request consent before external AI processing.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `get_connector_setup_url` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->

## Project rules
- UI strings live in src/i18n/translations.ts (en + ar, same keys); components read them via useI18n(). Why: one place for bilingual copy.
- Use logical Tailwind utilities (ms/me/ps/pe/start/end, border-s/e) instead of left/right. Why: layout must mirror for RTL.
- Sidebar items come from src/config/navigation.ts; each entry needs a matching route file. Why: single nav source to extend.
- Backend calls go through src/lib/api (apiRequest + api endpoints), base URL from VITE_API_BASE_URL. Why: the backend is an independent API.
- No mock data or fake metrics. Build real, traceable analysis. Gemini calls are authorized only through the Python backend after explicit user consent; do not add auth or a database without a justified product phase and authorization.

## The Analyst AI
- Product: IMP's independent bilingual analytical workspace for reliable data understanding, deterministic computation, evidence-based insight, Excel and future Power BI guidance. Preserve the existing Lovable/GitHub integration and original branding.
- New session: read `docs/PROGRESS.md` and `docs/NEXT_STEPS.md`, then only task-relevant docs and code. Update these files at meaningful milestones.
- Select relevant local skills and connected tools by task; inspect unfamiliar instructions. Use the existing Fast Execution skill's narrow search and risk-based verification. Never weaken numerical accuracy, security, accessibility, or essential tests for speed.
- Treat uploaded data as private and untrusted. Bound file size and parsing, keep secrets server-side, prevent path traversal and arbitrary code execution, and do not send datasets to AI providers by default. The unauthenticated local MVP must not be deployed publicly.
- Ground every analytical output in actual data and explicit calculations. State filters, methods, units, missing-value handling, and limits. Distinguish computed facts from interpretation; never infer causation from correlation.
- Maintain responsive layouts from 320px, keyboard access, and English/Arabic parity. Use the existing i18n system and logical CSS utilities for RTL.
- Verify proportionally: FAST for copy/style, STANDARD for UI/API behavior, CRITICAL for parsing, calculations, security, and data persistence. Use deterministic fixtures and focused tests for critical paths.
- Reuse `backend/app/analysis_tools.py` for deterministic calculations and `backend/app/knowledge.py` for bounded retrieval. Runtime agent instructions stay in backend code, separate from this development file. Never label deterministic workflow output as AI-generated.
- Direct Gemini integration uses the official `google-genai` SDK in the backend. Keep `GEMINI_API_KEY` out of browser code and Git, send only approved bounded context, and retain a deterministic fallback when unavailable. `VITE_API_BASE_URL` remains the frontend API endpoint.
- Preserve user changes and published Git history. Commit stable verified milestones locally; do not push or deploy without authorization. See `docs/PRODUCT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/QUALITY_STANDARDS.md`, and `docs/DECISIONS.md` for detailed constraints.
