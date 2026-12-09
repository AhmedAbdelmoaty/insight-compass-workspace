# Implementation plan

1. **Local data workflow:** bounded CSV/XLSX upload, sheet inspection, schema, quality findings, preview, and honest errors; connect existing frontend.
2. **Deterministic analysis:** allowlisted operations for numerical and grouped summaries, provenance, and tests using local synthetic fixtures plus independently checked benchmark expectations.
3. **Insight and chart:** derive a factual finding from a selected metric and segment; chart computed rows with Recharts; validate mobile and RTL journeys.
4. **Later:** provider interface and controlled AI orchestration after approved credentials; Excel export; Power BI guidance; production auth/isolation and deployment review.

Each phase ends with focused validation and a local commit when stable. Actual completion is tracked only in `PROGRESS.md`.
