# Capability registry

| Capability | Available tool and use | Limit |
| --- | --- | --- |
| Focused execution | Local `fast-task-execution` skill for scoped edits and proportional checks | Project safety and tests take priority. |
| UI design/accessibility | Local `frontend-design`, `web-design-guidelines`; existing React/Tailwind/shadcn | Inspect instructions when applied; retain i18n and RTL. |
| Browser validation | `computer-use` skill and UI automation when a visual journey needs it | Requires a running app; use focused viewports. |
| Spreadsheets | `spreadsheets`, `excel-live-control`; backend pandas/openpyxl/XlsxWriter | No formula evaluation guarantee. |
| Python/API | Python 3.13 venv, FastAPI, pytest, Ruff | No dedicated Python skill needed. |
| Charts | Existing Recharts | Use computed data only. |
| GitHub/Lovable | Authenticated GitHub plugin, Lovable plugin, local Git | No push, publish, or destructive history edits without authorization. |
| Research | Web and source documentation; external research workspace | Verify licenses and attribution. |

No additional plugin or paid service is required for the local MVP. A real AI provider requires approved credentials and a separately reviewed data policy.
