# The Analyst AI

The Analyst AI is IMP's bilingual analytical workspace. Its current local MVP accepts real CSV and XLSX files, profiles sheets and data quality, and calculates grouped counts, sums, and means with a chart and source-row context. It preserves the original upload. AI messaging is explicitly unavailable until an approved provider is connected.

The frontend uses TanStack Start, React, TypeScript, Tailwind, and Recharts; the local analysis API uses FastAPI and pandas. Start with [current progress](docs/PROGRESS.md), [architecture](docs/ARCHITECTURE.md), and [next steps](docs/NEXT_STEPS.md). The product keeps independent branding and the existing GitHub/Lovable integration.

This project was built with [Lovable](https://lovable.dev).

## Local data analysis development

From the repository root, run `& .\scripts\dev.ps1` in PowerShell to start both services on loopback. The script requires the existing backend virtual environment and Bun, creates `.env.local` from `.env.example` if absent, and stops its backend process when you exit. Backend logs are stored in ignored `backend/.data`.

The dataset API is a **local, single-user development service**. Do not expose it publicly; it has no authentication or tenant isolation. From the repository root, start each process in a separate PowerShell terminal:

```powershell
& .\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

```powershell
Copy-Item .env.example .env.local
bun run dev
```

Open the local Vite URL, upload a UTF-8 CSV or XLSX file (up to 10 MB), and use **Datasets** to inspect sheets, quality, preview, and grouped analysis. Originals are stored under `backend/.data` and can be downloaded from the dataset page. Dataset IDs are retained only in this browser tab's session storage. No AI provider is connected. See [architecture](docs/ARCHITECTURE.md), [quality standards](docs/QUALITY_STANDARDS.md), and [current progress](docs/PROGRESS.md).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/d0c6456d-cd58-47db-a0d4-64238b1ece11).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? Install [Bun](https://bun.sh/docs/installation) and Node.js. The repository uses `bun.lock`.

```sh
git clone <this-repository-url>
cd <repository-name>
bun install --frozen-lockfile
bun run dev
```
