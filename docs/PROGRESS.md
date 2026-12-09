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
