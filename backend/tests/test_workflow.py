import asyncio

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.agent import Step, WorkflowRequest, execute_workflow
from backend.app.ai_provider import (
    Interpretation,
    InvalidProviderResponse,
    ProviderReply,
    ProviderRequest,
    ProviderUnavailable,
    UnconfiguredProvider,
    build_private_context,
    complete_with_provider,
    provider_state,
)
from backend.app.knowledge import retrieve


def test_retrieval_is_relevant_and_bounded():
    assert retrieve("Power BI DAX star schema")[0]["id"] == "power_bi"
    assert len(retrieve("sales finance hr operations marketing", limit=2)) == 2
    assert retrieve("unrelatedtoken") == []
    scoped = retrieve("How should I handle a blank denominator in DAX?", tools=["analyze_contribution"])
    assert any(item["id"] == "dax_safe_division" for item in scoped)
    assert all("verification" in item for item in scoped)


def test_bounded_workflow_contains_only_computed_evidence():
    frame = pd.DataFrame({"segment": ["A", "B"], "value": [2, 3]})
    request = WorkflowRequest(question="Compare sales segments", mode="thinking", steps=[Step(tool="group_and_aggregate", parameters={"group_by": "segment", "metric": "value", "operation": "sum"})])
    output = execute_workflow(frame, request)
    assert output["evidence"][0]["result"]["groups"][0]["value"] == 3
    assert output["interpretation"] is None
    assert output["provider_state"] == "unconfigured"
    assert output["thinking_prompts"]
    with pytest.raises(ValueError):
        WorkflowRequest(question="Analyze sales", steps=[Step(tool="inspect_dataset")] * 5)


def test_provider_boundary_does_not_activate_from_key_alone(monkeypatch):
    monkeypatch.setenv("LOVABLE_API_KEY", "test-only-secret")
    monkeypatch.setenv("ANALYST_AI_MODEL", "test-model")
    state = provider_state()
    assert state["calls_enabled"] is False
    assert "test-only-secret" not in str(state)
    context = build_private_context("Summarize sales", [{"tool": "inspect_dataset", "result": {"rows": 2, "columns": [{"name": "PrivateName", "type": "text"}]}, "provenance": {"source_rows": 2, "filtered_rows": 2}, "private_row": "discard"}], [])
    assert "private_row" not in str(context)
    assert "PrivateName" not in str(context)
    assert context["computed_evidence"][0]["result"]["rows"] == 2
    grouped = build_private_context("Compare segments", [{"tool": "group_and_aggregate", "result": {"groups": [{"group": "PrivateCustomer", "value": 2}]}, "provenance": {"source_rows": 2, "filtered_rows": 2}}], [])
    assert "PrivateCustomer" not in str(grouped)


def test_provider_contract_rejects_unsupported_claims_and_timeout():
    request = ProviderRequest(question="Compare segments", mode="analyst", model="approved-model", context={"computed_evidence": []})

    class GoodProvider:
        async def complete(self, request):
            return ProviderReply(interpretations=[Interpretation(kind="hypothesis", text="A process change could explain the difference.", evidence_ids=["step-1"])], usage_input_tokens=24, usage_output_tokens=12)

    good = asyncio.run(complete_with_provider(GoodProvider(), request, {"step-1"}))
    assert good.usage_input_tokens == 24
    with pytest.raises(InvalidProviderResponse):
        asyncio.run(complete_with_provider(GoodProvider(), request, {"step-2"}))

    class InventedNumber:
        async def complete(self, request):
            return ProviderReply(interpretations=[Interpretation(kind="hypothesis", text="Revenue rose by 25 percent.", evidence_ids=["step-1"])])

    with pytest.raises(InvalidProviderResponse):
        asyncio.run(complete_with_provider(InventedNumber(), request, {"step-1"}))
    with pytest.raises(ProviderUnavailable):
        asyncio.run(UnconfiguredProvider().complete(request))


def test_tool_and_workflow_api_reuse_uploaded_data(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    api = TestClient(main.app)
    uploaded = api.post("/datasets", files={"file": ("sample.csv", b"segment,value\nA,2\nB,3\n")})
    dataset_id = uploaded.json()["id"]
    tool = api.post(f"/datasets/{dataset_id}/tools", json={"tool": "group_and_aggregate", "parameters": {"group_by": "segment", "metric": "value", "operation": "sum"}})
    assert tool.status_code == 200
    assert tool.json()["result"]["groups"][0]["value"] == 3
    workflow = api.post(f"/datasets/{dataset_id}/workflow", json={"question": "Compare sales segments", "steps": [{"tool": "inspect_dataset"}]})
    assert workflow.status_code == 200
    assert workflow.json()["evidence"][0]["provenance"]["dataset_id"] == dataset_id
    assert api.post(f"/datasets/{dataset_id}/tools", json={"tool": "unknown"}).status_code == 422


def test_automatic_plan_asks_for_missing_metric_and_links_computed_facts():
    frame = pd.DataFrame({"segment": ["A", "A", "B", "B"], "amount": [10, 20, 4, 6], "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-02-01", "2024-02-02"])})
    ambiguous = execute_workflow(frame, WorkflowRequest(question="Why did sales change?"))
    assert [item["tool"] for item in ambiguous["evidence"]] == ["inspect_dataset", "check_data_quality"]
    assert ambiguous["clarification_questions"]
    assert ambiguous["story"]["findings"] == []
    no_aggregation = execute_workflow(frame, WorkflowRequest(question="What is the monthly trend?", metric="amount", date_column="date"))
    assert len(no_aggregation["evidence"]) == 2
    assert no_aggregation["clarification_codes"] == ["trend_aggregation"]
    trend = execute_workflow(frame, WorkflowRequest(question="What is the monthly trend?", metric="amount", date_column="date", aggregation="sum"))
    assert trend["plan"][-1]["tool"] == "analyze_trends"
    assert trend["story"]["findings"][0]["evidence_id"] == trend["evidence"][-1]["evidence_id"]
    assert trend["story"]["chart_specs"][0]["type"] == "line"
    assert trend["story"]["executive_summary"] is None
    comparison = execute_workflow(frame, WorkflowRequest(question="Compare segments", metric="amount", group_by="segment", aggregation="sum"))
    assert comparison["story"]["findings"][0]["values"]["groups"][0]["value"] == 30
