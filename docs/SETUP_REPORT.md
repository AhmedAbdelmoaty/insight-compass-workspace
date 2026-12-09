# The Analyst AI setup report

Prepared 2026-12-10. The existing Lovable-managed `AGENTS.md`, frontend stack, and `bun.lock` were preserved.

This records the environment preparation snapshot. For current implemented features, see [PROGRESS.md](PROGRESS.md).

## Environment readiness

- Clean `main` checkout of the configured GitHub repository at start. Git 2.54.0, Python 3.13.2, Node 24.14.0, npm 11.9.0 were present. Bun 1.4.5 was installed using the [officially documented npm method](https://bun.sh/docs/installation); `gh` and `uv` are optional and were not installed.
- Existing frontend: TanStack Start, React 19, TypeScript, Vite 8, Tailwind 4, Vitest; `src/lib/api` holds the independent API client. `bun install --frozen-lockfile` installed 517 packages without changing the lockfile.
- New isolated Python environment: `backend/.venv` (ignored by Git). Restore it with `py -3.13 -m venv backend\.venv` and `& .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt` in PowerShell. The local API was added in the subsequent MVP milestone documented in `PROGRESS.md`.

## Installed dependencies

Runtime requirements in `backend/requirements.txt`: FastAPI 0.166.0, Pydantic 2.14.4 for request/data validation, Uvicorn 0.56.0, pandas 2.3.3, openpyxl 3.1.5, XlsxWriter 3.3.5, and python-multipart 0.0.34. Development requirements in `backend/requirements-dev.txt`: pytest 9.2.0, HTTPX 0.29.0, and Ruff 0.17.6. NumPy 2.5.5 arrived as a pandas dependency; SciPy and DuckDB were not needed for the current foundation. Requirements use compatible version ranges rather than freezing unrelated transitive packages.

## Skills and plugins

- Discovered 223 local `SKILL.md` files. Relevant available skills: `fast-task-execution`, `frontend-design`, `web-design-guidelines`, `computer-use`, `spreadsheets`, `excel-live-control`, and `coderabbit:code-review`. There is no dedicated local Python or GitHub skill needed for this setup; Python CLI and the authenticated GitHub connector are available.
- **Fast Execution assessment:** its narrow search, risk-based FAST/STANDARD/CRITICAL verification, and stop-after-no-new-evidence guidance improve focus without waiving correctness or security. Applied here. Global skills were not modified.
- Exposed plugin families include Adobe, Automations, Canva, ChatGPT Space, Data, ElevenLabs, Figma, GitHub, Gmail, Google Calendar/Contacts/Drive, Lovable, Sites, and VideoZero. GitHub authentication was confirmed for this account; no active workspace-wide connections were listed. **Manual plugin authorization required for this setup: none.** A Kaggle account would be needed only for a future Kaggle download, so no plugin was installed speculatively.

## Research references and samples

- Separate research workspace: `D:\Projects_research\reference-repos` and `D:\Projects_research\sample-datasets`. Their READMEs record source links, licenses, attribution, and selected cases. No source repository or large benchmark archive was cloned.
- Inspected [Data Formulator](https://github.com/microsoft/data-formulator), [PandasAI](https://github.com/Sinaptik-AI/pandas-ai), [LIDA](https://github.com/microsoft/lida), and [SpreadsheetBench](https://github.com/EnvCommons/SpreadsheetBench). PandasAI's published Python support stops at 3.11 and its enterprise directory has separate terms, so it was not installed. Product branding, UX, and code remain independent.
- Consulted [Microsoft's star schema guidance](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema), [SQLBI's DAX context guide](https://www.sqlbi.com/articles/row-context-and-filter-context-in-dax/), [NIST's Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence), [pandas Excel I/O](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html), and [DuckDB CSV import](https://duckdb.org/docs/stable/data/csv/overview).
- Selected UCI Iris (CC BY 4.0) for small CSV checks and InfiAgent-DABench case 0 for numerical accuracy (mean fare **34.65**). Selected [SpreadsheetBench examples 1, 3, and 4](https://spreadsheetbench.github.io/v1/) as cell, cross-sheet, and changed-input cases without downloading its archive. Evaluated Kaggle's [CC0 Iris copy](https://www.kaggle.com/uciml/iris) but skipped the duplicate. The [Power BI Financial Sample](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-financial-download) is selected for Excel and aggregation checks; its [terms](https://learn.microsoft.com/en-us/power-bi/create-reports/sample-datasets#legal-guidelines-for-using-samples) limit use to internal reference and require `obviEnce ©` attribution.

## Verification and remaining blockers

- `bun run build` passed. `pip check` passed. FastAPI TestClient and a pandas → XlsxWriter → openpyxl round trip passed. `git diff --check` passed. The existing Vite config emits a tsconfig-paths migration notice; no generated or Lovable-managed config was changed.
- The official Microsoft workbook redirect did not respond, so that sample is cataloged but not downloaded. No blocker remains for local frontend or Python dependency development. AI, authentication, and database integration remain out of scope for the local MVP; the implemented analysis capability is documented in `PROGRESS.md`.
