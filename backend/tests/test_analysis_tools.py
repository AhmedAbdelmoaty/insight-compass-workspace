import pandas as pd
import pytest

from backend.app.analysis_tools import ToolError, run_tool


@pytest.fixture
def frame():
    return pd.DataFrame({
        "segment": ["A", "A", "B", "B"],
        "value": [10.0, 20.0, 5.0, None],
        "baseline": [8.0, 10.0, 5.0, 1.0],
        "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-02-01", "2024-02-02"]),
    })


def test_group_contribution_and_filter(frame):
    result = run_tool(frame, "analyze_contribution", {"group_by": "segment", "metric": "value", "operation": "sum"})
    assert result["result"]["groups"] == [
        {"group": "A", "value": 30.0, "share_percent": 85.71428571428571},
        {"group": "B", "value": 5.0, "share_percent": 14.285714285714285},
    ]
    filtered = run_tool(frame, "group_and_aggregate", {"group_by": "segment", "operation": "count", "filters": [{"column": "value", "operator": "ge", "value": 10}]})
    assert filtered["result"]["groups"] == [{"group": "A", "value": 2.0}]
    assert filtered["provenance"]["filtered_rows"] == 2


def test_trend_variance_correlation_and_outliers(frame):
    trend = run_tool(frame, "analyze_trends", {"date_column": "date", "metric": "value", "operation": "sum"})
    assert [p["value"] for p in trend["result"]["periods"]] == [30.0, 5.0]
    assert trend["result"]["periods"][1]["growth_percent"] == pytest.approx(-83.3333333333)
    variance = run_tool(frame, "analyze_variance", {"first": "value", "second": "baseline"})
    assert variance["result"]["total_difference"] == 12.0
    correlation = run_tool(frame, "analyze_correlation", {"first": "value", "second": "baseline"})
    assert correlation["result"]["paired_rows"] == 3
    assert "Correlation does not establish causation." in correlation["provenance"]["limitations"]
    outliers = run_tool(frame, "detect_outliers", {"column": "value"})
    assert outliers["result"]["outlier_count"] is None


def test_validation_and_empty_cases(frame):
    with pytest.raises(ToolError):
        run_tool(frame, "group_and_aggregate", {"group_by": "bad"})
    with pytest.raises(ToolError):
        run_tool(frame, "analyze_contribution", {"group_by": "segment", "metric": "value", "operation": "mean"})
    with pytest.raises(ToolError):
        run_tool(frame, "filter_data", {"filters": [{"column": "value", "operator": "gt", "value": "nonsense"}]})
    empty = run_tool(frame, "describe_column", {"column": "value", "filters": [{"column": "segment", "operator": "eq", "value": "Z"}]})
    assert empty["result"]["non_missing"] == 0
    assert empty["provenance"]["limitations"]


def test_distribution_and_pairwise_variance():
    frame = pd.DataFrame({"actual": [0.0, 1.0, 2.0, None], "target": [0.0, 2.0, 1.0, 9.0]})
    histogram = run_tool(frame, "analyze_distribution", {"column": "actual", "bins": 2})["result"]
    assert histogram["used_rows"] == 3
    assert sum(item["count"] for item in histogram["bins"]) == 3
    assert histogram["bins"][0]["count"] == 1
    variance = run_tool(frame, "analyze_variance", {"first": "actual", "second": "target"})["result"]
    assert variance["paired_rows"] == 3
    assert variance["total_difference"] == 0
    constant = run_tool(pd.DataFrame({"x": [4, 4, 4]}), "analyze_distribution", {"column": "x"})["result"]
    assert constant["bins"] == [{"lower": 4.0, "upper": 4.0, "count": 3}]
    with pytest.raises(ToolError):
        run_tool(frame, "analyze_distribution", {"column": "actual", "bins": 21})
