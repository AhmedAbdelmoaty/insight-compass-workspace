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


def retrieve(query: str, limit: int = 3) -> list[dict]:
    terms = set(re.findall(r"[a-z0-9_]+", query.lower()))
    scored = []
    for topic in TOPICS:
        tags = set(topic["tags"].split()) | {topic["id"]}
        score = len(terms & tags)
        if score:
            scored.append((score, topic))
    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [topic for _, topic in scored[: min(max(limit, 0), 5)]]
