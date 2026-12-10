# Next steps after conversation-first MVP

1. Restore reliable Gemini access: the current configured model returned HTTP 503; an alternate attempt returned HTTP 504. Check availability using `& .\backend\.venv\Scripts\python.exe -m scripts.check_gemini`. Do not paste or commit the key. Once connectivity succeeds, consent to a request using a nonsensitive fixture and verify live tool selection and evidence-grounded interpretation in both languages. Current AI success is verified only with deterministic test doubles.
2. Confirm the browser download contains the cleaned worksheet and cleaning summary; the same workbook passed an API integrity test. Check layout at 320px and 375px, keyboard flow, RTL chart labels, and accessibility. Review header detection with more real workbooks.
3. If broader cleaning is needed, add contextual operations one at a time with preview, row impact and explicit confirmation. Do not automatically impute consequential values or delete outliers.
4. Before public use, add authentication, user-level dataset isolation, retention policy and rate limits. The current local service is not safe for public trainee access.

Start locally with `& .\scripts\dev.ps1` after stopping any prior service on port 8000. Backend secrets belong in ignored `backend/.env.local`; the frontend URL is printed by Vite. Use `VITE_API_BASE_URL=http://127.0.0.1:8000` in ignored root `.env.local`.
