# Quality standards

- Verify counts, sums, means, ratios, grouped results, missingness, duplicates, empty data, zero denominators, and invalid types against independently computed expectations. State data source, sheet, columns, filters, and treatment of missing values.
- Validate CSV and XLSX byte content, limits, and malformed inputs before trusting metadata. Preserve original files. Never execute workbook macros, formulas, embedded instructions, or model-generated code.
- Treat data as confidential: avoid raw data in logs and external requests; use generated storage names. The local API is not a multi-user security boundary.
- Keep English and Arabic translation keys aligned, logical RTL layout, semantic labels, visible focus, and mobile layouts down to 320px. Communicate failures and unsupported actions directly.
- FAST: lightweight check for copy/style. STANDARD: focused UI/API integration and build. CRITICAL: deterministic numerical and adversarial file tests. Run milestone end-to-end checks once the vertical flow exists.
