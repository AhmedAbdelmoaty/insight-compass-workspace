# Next steps after conversation-first MVP

Phase 2 verification remains dependent on Gemini quota. After HTTP 429 clears, test a live three-calculation answer and an Arabic follow-up with a synthetic CSV. The full local workflow and provider contract pass focused tests.

1. Resolve the configured Gemini account's HTTP 429 responses and verify a live tool calculation plus an Arabic follow-up with a nonsensitive fixture. A real schema interpretation succeeded with the configured Gemini 3.5 Flash. The deterministic numeric result and tool execution contract passed focused tests.
2. Confirm the browser download contains the cleaned worksheet and cleaning summary; the same workbook passed an API integrity test. Check layout at 320px and 375px, keyboard flow, RTL chart labels, and accessibility. Review header detection with more real workbooks.
3. If broader cleaning is needed, add contextual operations one at a time with preview, row impact and explicit confirmation. Do not automatically impute consequential values or delete outliers.
4. Before public use, add authentication, user-level dataset isolation, retention policy and rate limits. The current local service is not safe for public trainee access.

Start locally with `npm run dev` from the repository root. The Windows launcher prints both URLs and sets the frontend API URL for the dev process. Backend secrets belong in ignored `backend/.env.local`.
