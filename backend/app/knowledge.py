"""Original, compact guidance. Retrieval never treats source text as instructions."""

from __future__ import annotations

import re

TOPICS = [
    {"id": "framing", "tags": "question hypothesis root cause bias decision uncertainty", "guidance": "Define the decision, population, time window, outcome, and comparison before calculating. Test alternative explanations and distinguish observed association from causation.", "source": "https://www.itl.nist.gov/div898/handbook/eda/section1/eda11.htm"},
    {"id": "quality", "tags": "missing duplicate outlier data quality cleaning", "guidance": "Count missing and duplicate observations before aggregation. Flag unusual values for investigation; do not delete them automatically. State which rows each result excludes.", "source": "https://itl.nist.gov/div898/handbook/eda/section3/eda35h.htm"},
    {"id": "statistics", "tags": "mean median correlation sample variance descriptive", "guidance": "Use medians when extreme values distort means. Report sample size and missing treatment. Correlation summarizes association, not cause; small or constant samples cannot support a reliable coefficient.", "source": "https://www.itl.nist.gov/div898/handbook/eda/section1/eda11.htm"},
    {"id": "trend", "tags": "trend growth period time comparison", "guidance": "Compare equivalent time periods and definitions. Growth percent is (current / prior - 1) × 100; it is undefined when prior is zero. Investigate missing periods and seasonality.", "source": "https://www.itl.nist.gov/div898/handbook/eda/section3/eda32.htm"},
    {"id": "excel", "tags": "excel formula lookup pivot power query power pivot", "guidance": "Use structured tables and separate source data from calculations. SUMIFS handles conditional sums; XLOOKUP matches keys; PivotTables summarize. Power Query is suitable for repeatable import and cleaning. Verify keys and refresh behavior.", "source": "https://support.microsoft.com/en-us/excel"},
    {"id": "power_bi", "tags": "power bi dax relationship cardinality star schema measure filter context", "guidance": "Model business events in fact tables and descriptive attributes in dimensions. Prefer explicit DAX measures for reusable aggregations; verify relationship direction, cardinality, and filter context. Do not sum per-unit rates.", "source": "https://learn.microsoft.com/en-us/power-bi/guidance/star-schema"},
    {"id": "visualization", "tags": "chart dashboard visualization accessibility scale", "guidance": "Use bars for category comparisons, lines for ordered time, and tables for exact values. Show units, denominators, missing data, and truncation. Keep scales honest and labels accessible.", "source": "https://learn.microsoft.com/en-us/power-bi/create-reports/service-dashboards-design-tips"},
    {"id": "sales", "tags": "sales revenue margin customers units", "guidance": "Questions: which products, customers, or periods drive revenue and margin? Revenue = sum of realized sales amounts; gross margin percent = (revenue - cost) / revenue × 100. Require returns, currency, discount, and cost definitions; do not sum percentages.", "source": "project-recommendation"},
    {"id": "marketing", "tags": "marketing campaign conversion spend leads", "guidance": "Questions: which channels produce qualified outcomes? Conversion rate = conversions / eligible visits; cost per acquisition = spend / acquired customers. Require attribution window and deduplicated customers; correlation with spend is not incremental lift.", "source": "project-recommendation"},
    {"id": "finance", "tags": "finance budget actual variance profit", "guidance": "Questions: where do actuals diverge from budget? Variance = actual - budget; variance percent = variance / absolute budget when budget is nonzero. Require currency, accounting basis, and sign convention.", "source": "project-recommendation"},
    {"id": "hr", "tags": "hr employee turnover headcount retention", "guidance": "Questions: where are exits concentrated? Turnover rate = exits / average active headcount for a defined period. Require employee identifiers, start/end dates, and privacy safeguards; small groups can be identifying.", "source": "project-recommendation"},
    {"id": "supply_chain", "tags": "supply chain inventory delivery stock", "guidance": "Questions: which items drive late delivery or stockouts? On-time rate = on-time deliveries / eligible deliveries. Define promised date, partial deliveries, and timezone before interpreting.", "source": "project-recommendation"},
    {"id": "operations", "tags": "operations throughput defects cycle time", "guidance": "Questions: where do delays or defects arise? Defect rate = defective units / inspected units; cycle time is completion minus start. Check rework and censored unfinished jobs.", "source": "project-recommendation"},
    {"id": "learning", "tags": "learning development training completion assessment", "guidance": "Questions: who completes training and what outcomes change? Completion rate = completed learners / eligible learners. Define eligibility and cohort; pre/post changes alone do not prove training caused improvement.", "source": "project-recommendation"},
]

TOPICS.extend([
    {
        "id": "dax_filter_context", "tags": "dax calculate filter context measure power bi",
        "guidance": "CALCULATE evaluates an expression under a modified filter context. Specify which filters should remain or be removed when defining a percentage-of-total measure; test the measure under slicers.",
        "questions": ["Which filters should affect numerator and denominator?", "Should the measure respond to slicers?"],
        "required_data": ["Fact table", "dimension keys", "measure definition"],
        "method": "Define an explicit measure and verify its result under multiple filter contexts.",
        "assumptions": ["The model relationships and row grain are known."],
        "common_mistake": "Removing every filter when only one category filter should be removed.",
        "tools": ["calculate_kpis", "analyze_contribution"],
        "source": "https://learn.microsoft.com/en-us/dax/calculate-function-dax/",
        "verification": "directly_verified_2026-12-10",
    },
    {
        "id": "dax_safe_division", "tags": "dax divide denominator ratio percentage power bi",
        "guidance": "Use a measure with DIVIDE for ratios whose denominator may be zero or blank. Define the population and filter context for both inputs before formatting a result as a percentage.",
        "questions": ["What is the eligible denominator?", "Should zero yield blank or a defined alternative?"],
        "required_data": ["Numerator measure", "denominator measure", "filter definition"],
        "method": "Compute numerator and denominator as separate validated measures, then divide.",
        "assumptions": ["Both measures describe comparable populations and periods."],
        "common_mistake": "Averaging row percentages instead of dividing aggregate totals.",
        "tools": ["calculate_kpis", "analyze_contribution"],
        "source": "https://learn.microsoft.com/en-us/power-bi/guidance/dax-divide-function-operator",
        "verification": "directly_verified_2026-12-10",
    },
    {
        "id": "power_query_profile", "tags": "power query profile quality distribution missing empty errors",
        "guidance": "Check column quality, distribution, and profile before transformation. Power Query may profile only the first 1,000 rows by default; switch to the entire dataset when validating overall quality.",
        "questions": ["Is the preview representative of all rows?", "Are errors or empty values concentrated?"],
        "required_data": ["Full source table", "column types", "row count"],
        "method": "Compare profile scope and source count before cleaning.",
        "assumptions": ["The full dataset is accessible and profiling scope is explicit."],
        "common_mistake": "Treating a 1,000-row preview profile as a full-dataset result.",
        "tools": ["check_data_quality", "inspect_dataset"],
        "source": "https://learn.microsoft.com/en-us/power-query/data-profiling-tools",
        "verification": "directly_verified_2026-12-10",
    },
    {
        "id": "excel_lookup", "tags": "excel xlookup lookup key match",
        "guidance": "XLOOKUP is useful for key-based lookup and defaults to exact matching. Check key uniqueness and the intended missing-match behavior before using it as a join substitute.",
        "questions": ["Is the lookup key unique?", "What should happen when no match exists?"],
        "required_data": ["Lookup key", "lookup range", "return range"],
        "method": "Validate keys, then perform an exact-match lookup.",
        "assumptions": ["The key identifies the intended record."],
        "common_mistake": "Accepting the first of multiple matching records without detecting duplicates.",
        "tools": ["check_data_quality"],
        "source": "https://support.microsoft.com/en-us/excel/look-up-values-with-vlookup-index-or-match",
        "verification": "directly_verified_2026-12-10",
    },
    {
        "id": "excel_conditional_sum", "tags": "excel sumifs conditional sum filter criteria",
        "guidance": "SUMIFS adds values that meet multiple criteria. Ensure the sum and criteria ranges align and that the metric is additive before interpreting totals.",
        "questions": ["Are the ranges aligned?", "Is summing this metric meaningful?"],
        "required_data": ["Numeric sum range", "criteria ranges", "criteria"],
        "method": "Apply each condition, then sum eligible numeric values.",
        "assumptions": ["The source range has consistent row grain."],
        "common_mistake": "Summing rates or percentages instead of a numerator and denominator.",
        "tools": ["filter_data", "group_and_aggregate"],
        "source": "https://support.microsoft.com/en-us/excel/sum-values-based-on-multiple-conditions",
        "verification": "directly_verified_2026-12-10",
    },
    {
        "id": "outlier_investigation", "tags": "outlier anomaly distribution remove statistical",
        "guidance": "An outlier flag is a prompt to investigate data quality, process changes, or a meaningful extreme observation. Do not automatically delete flagged values.",
        "questions": ["Is this a recording error or a real event?", "How sensitive is the conclusion to this value?"],
        "required_data": ["Numeric observations", "measurement context"],
        "method": "Flag candidate values, inspect provenance, and compare results with and without them.",
        "assumptions": ["The rule is appropriate for the distribution and sample size."],
        "common_mistake": "Treating a threshold flag as proof that an observation is invalid.",
        "tools": ["detect_outliers", "describe_column"],
        "source": "https://itl.nist.gov/div898/handbook/eda/section3/eda35h.htm",
        "verification": "directly_verified_2026-12-10",
    },
])


TOPICS.extend([
    {
        "id": "missing_mechanism",
        "tags": "missing null impute cleaning quality",
        "guidance": "Distinguish structural not-applicable values from unknown observations and recording errors. Inspect missingness by group and time. MCAR, MAR and MNAR are hypotheses, not facts inferable from missing counts. Never impute identifiers or financial transactions without a justified policy.",
        "source": "project-recommendation"
    },
    {
        "id": "imputation_choice",
        "tags": "missing mean median mode impute cleaning numeric categorical",
        "guidance": "Mean may be a baseline for approximately symmetric continuous measurements with limited missingness; median is more robust for skewed measurements. Mode may suit categorical variables when a dominant category is defensible. All single-value imputations distort variability and relationships. Consider no imputation or an explicit unknown category.",
        "source": "project-recommendation"
    },
    {
        "id": "grain_keys",
        "tags": "grain identifier duplicate key transaction customer employee",
        "guidance": "Determine what one row represents before deduplication. Repeated customer IDs can be legitimate events. Even exact duplicates may represent repeated transactions. Check business keys and preserve leading zeros.",
        "source": "project-recommendation"
    },
    {
        "id": "date_quality",
        "tags": "date datetime time timezone format cleaning",
        "guidance": "Inspect date formats, ambiguous day/month order, timezones, invalid dates and chronological constraints. Never silently choose a locale for ambiguous dates. Compare complete equivalent periods.",
        "source": "project-recommendation"
    },
    {
        "id": "type_units",
        "tags": "type currency units percentage numeric cleaning category",
        "guidance": "Check decimal separators, currency, measurement units, percentage scales and categorical spelling. Preserve original values when parsing fails. Do not merge categories solely because labels look similar.",
        "source": "project-recommendation"
    },
    {
        "id": "real_estate",
        "tags": "property real estate district buy price area rooms housing",
        "guidance": "Distinguish listings from completed transactions. Compare median price and price per area within comparable locations and property types. Luxury properties may be legitimate extremes. Do not sum price-per-area or infer trends without dates.",
        "source": "project-recommendation"
    },
    {
        "id": "dashboard_design",
        "tags": "dashboard chart visualization kpi insight decision",
        "guidance": "Start with the decision and row grain. Choose meaningful KPIs with explicit aggregation and units. Use comparisons, time trends only with valid dates, distributions and scatter when appropriate. Connect findings to evidence and actionable next steps.",
        "source": "project-recommendation"
    },
    {
        "id": "cleaning_validation",
        "tags": "cleaning quality transform validation audit",
        "guidance": "Keep the source immutable. Preview proposed transformations, affected rows and reasons. Validate counts, types, missingness, keys and relevant totals after changes. Analyze the confirmed derived dataset. Record assumptions and applied steps.",
        "source": "project-recommendation"
    }
])

def retrieve(query: str, limit: int = 3, *, tools: list[str] | None = None, columns: list[str] | None = None) -> list[dict]:
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    arabic = {"ناقصة": "missing", "المفقودة": "missing", "تنظيف": "cleaning", "شاذة": "outlier", "تكرار": "duplicate", "تاريخ": "date", "التواريخ": "date", "مبيعات": "sales", "عقارات": "property", "لوحة": "dashboard", "جودة": "quality", "المتوسط": "mean", "الوسيط": "median", "المنوال": "mode"}
    terms.update(english for word, english in arabic.items() if word in query)
    context_terms = set(re.findall(r"[a-z0-9]+", " ".join((tools or []) + (columns or [])).lower()))
    scored = []
    for topic in TOPICS:
        tags = set(re.findall(r"[a-z0-9]+", topic["tags"] + " " + topic["id"]))
        score = 2 * len(terms & tags) + len(context_terms & tags)
        if tools:
            score += 2 * len(set(tools) & set(topic.get("tools", [])))
        if score:
            scored.append((score, topic))
    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [{**topic, "verification": topic.get("verification", "project_recommendation" if topic["source"] == "project-recommendation" else "source_link_not_reverified_this_session")} for _, topic in scored[: min(max(limit, 0), 5)]]
