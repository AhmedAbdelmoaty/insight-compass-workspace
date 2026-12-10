import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.insights import discover


def test_grounded_segment_concentration_and_month_change():
    frame = pd.DataFrame({
        "segment": ["A", "A", "B", "B", "B"],
        "amount": [40.0, 50.0, 5.0, 5.0, None],
        "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-02-01", "2024-02-02", "2024-02-03"]),
    })
    found = {item["kind"]: item for item in discover(frame, metric="amount", group_by="segment", date_column="date")}
    assert found["missing_values"]["evidence"]["count"] == 1
    assert found["segment_difference"]["evidence"]["difference"] == 80
    assert found["concentration"]["evidence"]["share_percent"] == 90
    assert found["period_change"]["evidence"]["growth_percent"] == pytest.approx(-88.8889)
    assert all(item["classification"] == "observation" for item in found.values())


def test_insights_avoid_unsupported_cases():
    frame = pd.DataFrame({"segment": ["A", "B"], "amount": [1, -1], "date": pd.to_datetime(["2024-01-01", "2024-02-01"])})
    assert not {"concentration", "segment_difference", "period_change"} & {item["kind"] for item in discover(frame, metric="amount", group_by="segment", date_column="date")}
    with pytest.raises(ValueError):
        discover(frame, metric="segment")


def test_insights_api_uses_uploaded_file(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    api = TestClient(main.app)
    upload = api.post("/datasets", files={"file": ("sample.csv", b"segment,amount\nA,10\nA,20\nB,2\nB,2\n")})
    dataset_id = upload.json()["id"]
    response = api.post(f"/datasets/{dataset_id}/insights", json={"metric": "amount", "group_by": "segment"})
    assert response.status_code == 200
    assert response.json()["findings"][0]["scope"]["source_rows"] == 4
    assert api.post(f"/datasets/{dataset_id}/insights", json={"metric": "segment"}).status_code == 422
