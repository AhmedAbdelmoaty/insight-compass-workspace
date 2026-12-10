import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.power_bi import advise


def test_schema_guidance_and_safe_dax_templates():
    frame = pd.DataFrame({"Region": ["A", "A", "B", "B"], "Sales Amount": [1, 2, 3, 4], "Date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"])})
    result = advise(frame, "Sales Amount")
    assert result["dimension_candidates"] == ["Region"]
    assert result["date_candidates"] == ["Date"]
    assert result["measures"][1]["dax"] == "Total Sales Amount = SUM('FactData'[Sales Amount])"
    assert all(item["status"] == "template_not_executed" for item in result["measures"])
    assert "not executed" in result["limitations"][0]
    with pytest.raises(ValueError):
        advise(frame, "Region")
    unsafe = frame.rename(columns={"Sales Amount": "Amount]evil"})
    assert len(advise(unsafe, "Amount]evil")["measures"]) == 1


def test_power_bi_api_uses_uploaded_schema(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    api = TestClient(main.app)
    dataset_id = api.post("/datasets", files={"file": ("source.csv", b"Region,Sales Amount\nA,1\nA,2\nB,3\nB,4\n")}).json()["id"]
    response = api.get(f"/datasets/{dataset_id}/power-bi", params={"metric": "Sales Amount"})
    assert response.status_code == 200
    assert response.json()["dimension_candidates"] == ["Region"]
    assert response.json()["measures"][1]["status"] == "template_not_executed"
    assert api.get(f"/datasets/{dataset_id}/power-bi", params={"metric": "Region"}).status_code == 422
