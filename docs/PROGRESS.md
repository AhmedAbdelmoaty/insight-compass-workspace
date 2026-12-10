# Progress

## Functional MVP update (2026-12-10)

- Verified `npm run dev` on Windows after checking the backend log and a live health response. The recent backend logs showed successful startup. The launcher now includes the actual error tail if a future startup fails.
- Gemini may request up to three complementary validated calculations in one turn, followed by one evidence-grounded answer. The response language follows the latest question, with explicit language requests taking priority. HTTP 429 stops immediately and reports rate limiting or exhausted quota. The prior live session returned HTTP 429, so new live calls were skipped.
- Data quality evidence includes missing values, duplicate rows, mixed numeric text and inconsistent category labels. The chat previews duplicate removal or removal of rows missing the sole numeric measure before a confirmed derived workbook export. The original upload is preserved.
- Dashboard requests on compatible data now show computed KPI totals, category comparisons and monthly trends. The category chart offers an interactive filter. A representative local browser run showed CSV upload, quality findings, a bar chart, a trend chart, filter selection and a cleaning preview that reduced five rows to three.
- Focused tests use a provider double to verify a complete upload, three-tool analysis, cleaning preview, workbook export and Arabic follow-up. TypeScript, targeted ESLint and production build passed. Real Gemini multi-tool execution remains limited by account quota.

## Phase 1 stability (2026-12-10)

- Gemini answers directly in plain text or selects one validated read-only tool. Explicit whole-column totals and averages use Python before the model responds. Session context includes recent questions and, with consent, column names and conservative semantic roles. The provider receives bounded summaries and aliases for group values.
- The adapter owns a two-attempt budget for temporary server and network failures. Quota responses surface immediately. An invalid tool can be followed by a plain answer, and computed evidence remains available if generation fails.
- The chat uses inline, dataset-scoped consent. Windows `npm run dev` allocates a loopback backend port and gives the frontend that URL. CSV import accepts common delimited UTF-8 and BOM UTF-16 exports and preserves long-filename uploads.
- With installed SDK 1.75.0 and configured Gemini 3.5 Flash, the live API identified the synthetic invoice identifier, dimension and revenue measure. One tool request was unusable and recovered to a text answer. Subsequent checks hit HTTP 429, including the Arabic follow-up. The numerical workflow still computed the exact synthetic revenue total of 400. Focused tests exercise valid tool selection, malformed requests, timeouts and retry recovery without external calls.

## Conversation-first MVP acceptance (2026-12-10)

- **Implemented:** Main navigation now opens a bilingual conversation with CSV/XLSX attachment, drag and drop, suggested prompts, per-tab conversation history, New Analysis, and follow-up questions using the same dataset. The primary navigation no longer exposes the specialist pages; their routes and backend tools remain available internally.
- **Implemented:** CSV/XLSX import detects a plausible header below title/metadata rows, selects the strongest tabular worksheet when no sheet is specified, aliases duplicate headers, and reports confidence/structure. Automatic local planning selects safe unambiguous metrics and explains assumptions; it produces computed quality, summary, comparison, trend, distribution, correlation and outlier evidence. Recharts renders bar, line, histogram and scatter charts; a computed quartile plot shows spread and potential outliers. A two-chart dashboard is generated when requested and compatible fields exist.
- **Implemented:** Quality findings produce cautious cleaning guidance. Exact-duplicate removal can be previewed, confirmed, and downloaded as a new XLSX with a cleaning reason and impact; original uploads stay unchanged. Broader imputation, outlier correction and arbitrary cleaning are not implemented.
- **Gemini connectivity:** The configured local model `gemini-3.8-flash` returned HTTP 503 in a real minimal SDK call. A second model attempt with `gemini-3.6-flash` returned an empty response at a tiny token budget and HTTP 504 with a larger budget. This is an external availability blocker, not a successful AI analysis. The backend now makes at most three attempts with bounded exponential backoff on temporary HTTP/network failures; local calculations still return with an explicit failed AI status. No uploaded file was sent to Gemini during these checks.
- **Verified:** 23 focused backend tests passed, including clean CSV + follow-up, Excel header at row four, missing/outlier detection, confirmed cleaned workbook integrity, Arabic assumptions, dashboard planning, provider retries and privacy contracts. TypeScript, targeted ESLint, and production build passed. Actual browser checks passed for CSV upload → calculated comparison → follow-up and for missing/outlier assessment → duplicate-cleaning preview → confirmed download action. An XLSX upload with row-four headers and an Arabic chart response also passed in the browser.
- **Limitations:** A pre-existing backend on port 8000 initially gave a stale answer; the current code passed when served on a clean port. `scripts/dev.ps1` now detects an occupied backend port instead of silently attaching to the old process. The live Gemini tool-selection and interpretation path remains unverified while requests return 503/504. Browser layout at 320px, keyboard and screen-reader acceptance, and downloaded-file inspection from the browser remain to verify. The application has no authentication or per-user storage isolation and must remain local/access-restricted.
- **Local startup:** Stop any previous service on port 8000, then from the repository root run `& .\scripts\dev.ps1`. The script uses `backend/.venv` and Bun, starts the backend at `http://127.0.0.1:8000`, and prints the frontend URL. `backend/.env.local` holds `GEMINI_API_KEY` and `ANALYST_AI_MODEL`; `.env.local` holds `VITE_API_BASE_URL=http://127.0.0.1:8000`. External AI is opt-in per message.

## Direct Gemini integration (2026-12-10)

- **Implemented:** The approved architecture now calls Gemini directly from FastAPI through the official `google-genai` SDK. A consented workflow may ask the model for one structured read-only tool proposal, maps redacted field aliases to real columns, validates the request in the existing analytical registry, then requests one evidence-grounded interpretation. Runtime instructions and knowledge retrieval are reused. The deterministic workflow remains the fallback.
- **Privacy/configuration:** `GEMINI_API_KEY` and `ANALYST_AI_MODEL` are backend-only settings; local values belong in ignored `backend/.env.local`. The frontend sees availability, never credentials, and asks for per-request consent. Raw files, rows, dataset IDs, and original field/group labels are excluded from model context. Backend origins and trusted hosts are configurable with restrictive local defaults. `gemini-3.8-flash` is the stable model ID from Google's official catalog; account availability still needs a live test.
- **Verification:** 16 focused backend tests passed, including mocked SDK transport, API consent, tool validation, fallback, timeout, malformed response, numerical evidence, and privacy checks. Ruff, TypeScript, targeted ESLint, and one production build passed. No live Gemini call or browser/visual acceptance test was run. One upstream Starlette TestClient deprecation warning remains. See `AI_ACTIVATION.md` for startup.
- **Limit:** The local service remains unauthenticated and single-user. Model recommendations do not execute cleaning; confirmed derived export remains separate. Earlier notes below describe the historical Lovable Gateway plan and are superseded by this approved direct Gemini decision.

## Verified setup

The 2026-12-10 environment setup passed the frontend build, Python dependency check, FastAPI smoke check, and Excel round trip. See `SETUP_REPORT.md`. The repo has no production backend, authentication, or AI connection yet.

## Verified local MVP milestone

- CSV and XLSX upload API with 10 MB compressed file limit, workbook sheet selection, preserved originals, generated storage IDs, 50 MB workbook expansion bound, and row/column/cell bounds. The browser uploads through `src/lib/api` and shows progress and localized errors.
- Dataset page shows actual sheet, row/column counts, missing cells, duplicate rows, unnamed headers, mixed numeric/text warnings, column types and numeric summaries, and an unrounded 10-row preview.
- User selects a grouping and count, sum, or mean. The API returns computed values with source/used row counts; the page shows a factual highest group, chart, and accessible result table. No AI-generated result is presented.
- Six focused backend tests, Ruff, TypeScript, targeted ESLint, the frontend routing test, and the production build passed at the milestone. A live browser upload of the DABench CSV showed 715 rows and Fare mean 34.65, then a grouped Fare chart in Arabic. XLSX sheet handling was tested through the API. The benchmark file stays outside the repository.

## Limits

This is a local single-user service. There is no authentication, tenant isolation, retention policy, AI model connection, or direct PBIX editing. The in-app browser's narrowest effective viewport in the earlier session was 444 CSS pixels, so 320px has not been visually verified. Calculation displays are general-purpose floating-point numbers; currency- or rate-specific semantics remain user decisions.

## Overnight backend milestone

- Added validated analytical tool endpoints for inspection, quality, filtering, descriptive statistics, grouped aggregation, KPI summaries, trends and growth, segment difference, variance, contribution, correlation, outlier flags, deterministic quality insights, and cleaning previews. Each tool returns row provenance, filters, missing treatment, and limitations. No uploaded original is changed.
- Added compact original knowledge topics covering analytical reasoning, statistics, Excel, Power BI, visualization, and seven business domains. Keyword retrieval returns only matching topics. Microsoft Learn and NIST references were checked; project-specific domain KPI guidance is labeled as such.
- Added a bounded four-step deterministic workflow and separate provider status/context boundary. It never claims an AI interpretation or makes a model call. The context builder limits evidence size and excludes source rows. A key alone does not enable calls.
- Focused analytical, workflow, API, and provider tests passed; Ruff passed. No browser or visual testing was run this session, per owner instruction. No new dependencies were installed.
- Added a Data + Summary XLSX export of parsed values, linked from the bilingual dataset page. The original is unchanged; source formulas, styling, macros, and unsupported workbook features are not preserved. Text resembling a formula stays text. Export integrity was checked with openpyxl.
- Milestone validation: 14 backend tests passed, Ruff passed, TypeScript passed, and the frontend production build passed. The existing TestClient emits one upstream deprecation warning. No browser, Playwright, or visual inspection was run in this session.
- Local commits: `b3752e0` (analytical tools), `b11418e` (knowledge and bounded workflow), `c05cc24` (safe XLSX export and bilingual download).

### Activation gap

Historical activation plan, superseded by the owner-approved direct Gemini integration documented at the top of this file. The unauthenticated service must stay access-restricted until access control and tenant isolation exist.

Run locally from the repository root in separate PowerShell terminals: `& .\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`; `Copy-Item .env.example .env.local` if needed, then `bun run dev`. No dependencies were added in this session. Next development task: expose selected validated analytical tools in the bilingual dataset UI with explicit metric definitions.

## Persistent product mission — workspace slice

- Mission and measurable backlog saved in `OVERNIGHT_MISSION.md` and `PLANS.md`.
- The dataset page now exposes descriptive statistics, grouped comparison, contribution, trend/growth, correlation, outlier flags, and cleaning preview through bilingual controls. It supports an optional exact-value filter, column-type-based choices, actual result charts/tables, row counts, and limitations. This is a first usable subset of Phase A; variance, distribution, richer filters, and business-specific KPI definitions remain.
- Consolidated TypeScript, targeted ESLint, and production build passed. No browser, Playwright, screenshot, or visual inspection was run; 320px and RTL acceptance remain deferred.
- Local commit for context: `2ea36b3`. The workspace slice is committed separately. No push is authorized by this mission.

## Computed insights slice

- Added ranked deterministic observations for missing values, exact duplicates, group total differences, high contribution, and last two populated months. Findings carry numerical evidence, method, source/used row counts, limitations, and a follow-up question; they do not claim causation or statistical significance.
- Replaced the Insights placeholder with bilingual controls for numeric metric, grouping, and date. It reads the active uploaded dataset and displays actual computed findings. No AI provider is called.
- Three focused insight tests passed, including the real upload-to-API path; Ruff, TypeScript, and targeted ESLint passed. Browser/visual acceptance remains deferred. This covers a conservative subset of Phase B; broader patterns and relevance ranking remain.

## Computed dashboard slice

- Replaced the Dashboards placeholder with a bilingual, data-driven view of selected numeric metric: total, mean, median, value count, grouped sum chart/table, and monthly sum chart/table where compatible columns exist. An exact-value filter is sent to every calculation, and the page shows row scope and aggregation caveats.
- TypeScript, targeted ESLint, and one production build passed. No visual/browser validation was run. Chart accessibility, true 320px layout, dashboard specification persistence, and additional chart types remain to verify or implement.

## Analytical Excel report slice

- Added a configurable `/datasets/{id}/report.xlsx` endpoint and bilingual Excel page. Users choose a numeric metric, optional group/date fields, workbook sheet, and whether to include parsed source data. The new workbook contains Overview, Data quality, Computed insights, optional Group summary and Monthly trend with charts, and optional Parsed data.
- Workbook calculations reuse validated tools and insight rules. XlsxWriter writes untrusted strings as strings with formula/URL conversion disabled. The source file is unchanged; source formulas, formatting, macros, and unsupported features are explicitly not preserved.
- Focused XLSX integrity tests passed, including calculation checks, formula-like text, and original-file preservation. Ruff, TypeScript, targeted ESLint, and one production build passed. Visual acceptance remains deferred.

## Knowledge retrieval slice

- Added structured runtime modules for DAX filter context and safe division, Power Query profiling, Excel lookup and conditional sums, and outlier investigation. Each has operational questions, required inputs, method, assumptions, common mistake, tool mapping, source URL, and direct verification status. Existing project-specific guidance is labeled separately.
- Retrieval now weights the user question, selected tools, and dataset column names; the bounded workflow uses that context. Focused retrieval/workflow tests and Ruff passed. No embedding service or new dependency was added.

## Power BI assistant foundation

- Replaced the placeholder with a bilingual page grounded in the uploaded table schema. It identifies numeric candidates, low-cardinality descriptive fields, parsed dates, missing-value checks, model cautions, and safe DAX templates for row count and a selected metric.
- Guidance explicitly says that row grain, keys, additive meaning, relationships, filter context, and date table must be validated. The generated expressions are templates for a table named `FactData`; they were not executed in Power BI. No PBIX/PBIP/PBIR integration is claimed.
- Focused schema/API tests passed; Ruff, TypeScript, targeted ESLint, and one production build passed. Visual acceptance is deferred.

## Guided analyst runtime slice

- Replaced the AI Analyst placeholder with a bilingual guided workflow. Users state a question, choose Analyst or Analytical Thinking mode, and select an overview, group comparison, or trend based on real column types. The page calls the bounded validated workflow, displays computed evidence and relevant retrieved knowledge, and asks clarification questions in Thinking mode.
- No model answer is simulated. The page states AI interpretation is unavailable. Four focused workflow tests, Ruff, TypeScript, targeted ESLint, and one production build passed. No browser testing was run.
- The previous Lovable Gateway research was inconclusive; that integration direction was superseded by the approved direct Gemini backend. The local unauthenticated service is not ready for public access.

## Distribution and variance slice

- Added a validated equal-width numeric histogram tool with fixed-value and empty-data handling, plus user-facing distribution chart/table. Added paired numeric variance controls and output (actual minus target) in the bilingual dataset workspace.
- Focused numerical fixtures cover bin totals, fixed values, missing pairs, and invalid bin counts. Ruff, TypeScript, targeted ESLint, and a consolidated production build passed. Visual acceptance remains deferred.

## Local privacy control

- Added an explicit delete action in the dataset page with bilingual confirmation. `DELETE /datasets/{id}` removes only the UUID-scoped local upload directory; the browser clears the active ID after success. The API client now accepts 204 No Content.
- Focused API test verified one dataset is removed while another remains and invalid IDs are rejected. Ruff, TypeScript, and targeted ESLint passed. This is a local control, not a retention policy or multi-user isolation.

## Demo v0.1 workspace (2026-12-10)

- The main conversation route now presents five dataset views: Overview, Data Quality, Data Preparation, Dashboard, and Insights. The assistant is a collapsible side panel; existing analysis and chart components remain in use.
- Profiles expose semantic column roles from the existing backend classifier. Confirmed cleaning creates a separately stored XLSX dataset, logs its source and cleaning parameters, activates the new dataset in the conversation, and preserves the original upload. Subsequent tool and workflow requests use the cleaned dataset ID.
- Verified: 23 focused backend tests, TypeScript, targeted ESLint, and production build. The representative API fixture covers upload, cleaning preview, confirmation, unchanged original, calculated group sums, and follow-up workflow provenance. No browser visual test was run.
- One live Gemini request returned HTTP 429 (quota exhausted); no further live requests were made. Model reasoning and the complete visual flow remain unverified against a live provider. The app is local and unauthenticated; it must not be publicly exposed.
- Start from repository root with `npm run dev`.

## Final MVP readiness sprint (2026-12-10)

- **Implemented and focused-verified:** A bounded automatic analytical plan now inspects dataset structure and quality, asks for explicit metric/date/group/aggregation definitions, and executes registered validated tools only. Results include evidence IDs, deterministic findings, cautious chart specifications, and provenance. Analyst and Analytical Thinking modes share this engine. Three short previous questions inform knowledge retrieval; no model conversation or interpretation is claimed.
- **Implemented and focused-verified:** A server-only provider contract bounds context, output, timeout, and usage fields. Privacy context excludes uploaded rows and redacts field and group labels by default. Response validation rejects unknown evidence IDs and model-authored numerical claims. Credentials do not enable paid calls. Runtime model instructions are separate from `AGENTS.md`.
- **Implemented and focused-verified:** Cleaning preview can be followed by explicit confirmation and a new XLSX download using the same validated duplicate and missing-row rules. The API rejects unconfirmed or stale previews. Formula-like text remains text; original uploads stay unchanged. This is limited row removal, not imputation or a general ETL platform.
- **Frontend:** Bilingual guided analysis exposes optional business context, deliberate field and aggregation choices, localized clarification, and recent-question continuity. The existing cleaning view offers the confirmed derived download. No AI output is simulated.
- **Verification:** 13 focused backend tests passed (workflow, analysis tools, Excel), plus Ruff, TypeScript, targeted ESLint, and a production build. One upstream Starlette TestClient deprecation warning remains. No browser, Playwright, screenshot, paid model, or live gateway test was run. No dependencies were installed.
- **Historical gap, now superseded:** The earlier Lovable Gateway adapter was not implemented. The approved direct Gemini adapter and per-request consent now replace it. Live account/model access remains unverified, and the local app is not suitable for public trainee access.
- **Local startup:** From the repository root in PowerShell, `& .\scripts\dev.ps1` starts both services. Or run `& .\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` and `bun run dev --host 127.0.0.1` in separate terminals. `.env.local` needs `VITE_API_BASE_URL=http://127.0.0.1:8000`; the script copies `.env.example` when absent.
