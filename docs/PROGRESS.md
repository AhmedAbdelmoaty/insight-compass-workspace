# Progress

## Verified setup

The 2026-12-10 environment setup passed the frontend build, Python dependency check, FastAPI smoke check, and Excel round trip. See `SETUP_REPORT.md`. The repo has no production backend, authentication, or AI connection yet.

## Verified local MVP milestone

- CSV and XLSX upload API with 10 MB compressed file limit, workbook sheet selection, preserved originals, generated storage IDs, 50 MB workbook expansion bound, and row/column/cell bounds. The browser uploads through `src/lib/api` and shows progress and localized errors.
- Dataset page shows actual sheet, row/column counts, missing cells, duplicate rows, unnamed headers, mixed numeric/text warnings, column types and numeric summaries, and an unrounded 10-row preview.
- User selects a grouping and count, sum, or mean. The API returns computed values with source/used row counts; the page shows a factual highest group, chart, and accessible result table. No AI-generated result is presented.
- Six focused backend tests, Ruff, TypeScript, targeted ESLint, the frontend routing test, and the production build passed at the milestone. A live browser upload of the DABench CSV showed 715 rows and Fare mean 34.65, then a grouped Fare chart in Arabic. XLSX sheet handling was tested through the API. The benchmark file stays outside the repository.

## Limits

This is a local single-user service. There is no authentication, tenant isolation, retention policy, AI model connection, Excel export, or direct PBIX editing. The in-app browser's narrowest effective viewport was 444 CSS pixels, so 320px has not been visually verified. Calculation displays are general-purpose floating-point numbers; currency- or rate-specific semantics remain user decisions.

## Overnight backend milestone

- Added validated analytical tool endpoints for inspection, quality, filtering, descriptive statistics, grouped aggregation, KPI summaries, trends and growth, segment difference, variance, contribution, correlation, outlier flags, deterministic quality insights, and cleaning previews. Each tool returns row provenance, filters, missing treatment, and limitations. No uploaded original is changed.
- Added compact original knowledge topics covering analytical reasoning, statistics, Excel, Power BI, visualization, and seven business domains. Keyword retrieval returns only matching topics. Microsoft Learn and NIST references were checked; project-specific domain KPI guidance is labeled as such.
- Added a bounded four-step deterministic workflow and separate provider status/context boundary. It never claims an AI interpretation or makes a model call. The context builder limits evidence size and excludes source rows. A key alone does not enable calls.
- Focused analytical, workflow, API, and provider tests passed; Ruff passed. No browser or visual testing was run this session, per owner instruction. No new dependencies were installed.
- Local commit: `b3752e0` (analytical tools). The subsequent knowledge and workflow slice is committed separately.

### Activation gap

The Lovable gateway adapter is not implemented. Tomorrow: confirm its approved server-side endpoint and model/tool-call contract, provision `LOVABLE_API_KEY` in Lovable Secrets, select `ANALYST_AI_MODEL` server-side, review what computed evidence may leave the service, implement and test the bounded gateway request/response and timeout path, then enable AI UI. The unauthenticated service must stay local until access control and tenant isolation exist.
