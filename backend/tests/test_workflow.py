import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.agent import Step, WorkflowRequest, execute_workflow
from backend.app.ai_provider import build_private_context, provider_state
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
    context = build_private_context("Summarize sales", [{"tool": "inspect_dataset", "result": {"rows": 2}, "provenance": {"source_rows": 2}, "private_row": "discard"}], [])
    assert "private_row" not in str(context)
    assert context["computed_evidence"][0]["result"]["rows"] == 2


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
