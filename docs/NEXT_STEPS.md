# Next steps after Gemini integration

1. Place a valid key in ignored `backend/.env.local` (`GEMINI_API_KEY`) and confirm an accessible stable model (`ANALYST_AI_MODEL=gemini-3.8-flash`). Run `& .\scripts\dev.ps1` from the repository root. See `AI_ACTIVATION.md` for status and consented smoke-test steps.
2. Test one nonprivate CSV end to end in Analyst and Analytical Thinking modes. Check each model interpretation against computed evidence, tool provenance, and units. Verify Arabic/English wording and RTL, 320px/375px layout, keyboard use, and cleaning confirmation. Live provider availability and visual acceptance remain unverified.
3. Before any public trainee access, implement authentication, per-user dataset isolation, retention and deletion policy, rate limits, and a security/privacy review. Keep the current deployment local or otherwise access-restricted.
