from fastapi.testclient import TestClient

from backend.app import main


def test_confirmed_clean_copy_is_analyzable_and_original_is_preserved(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    api = TestClient(main.app)
    source = b"segment,value\nA,10\nA,10\nB,5\nB,\n"
    uploaded = api.post("/datasets", files={"file": ("sales.csv", source, "text/csv")})
    assert uploaded.status_code == 201
    original = uploaded.json()
    preview = api.post(
        f"/datasets/{original['id']}/tools",
        json={"sheet": original["sheet"], "tool": "clean_dataset", "parameters": {"drop_duplicates": True, "drop_missing_in": []}},
    )
    assert preview.status_code == 200
    assert preview.json()["result"]["rows_after"] == 3
    request = {
        "sheet": original["sheet"],
        "parameters": {"drop_duplicates": True, "drop_missing_in": []},
        "expected_rows_after": 3,
        "confirm": True,
        "reason": "Confirmed exact duplicate removal",
    }
    assert api.post(f"/datasets/{original['id']}/cleaned", json={**request, "confirm": False}).status_code == 422
    assert api.post(f"/datasets/{original['id']}/cleaned", json={**request, "expected_rows_after": 2}).status_code == 409
    created = api.post(f"/datasets/{original['id']}/cleaned", json=request)
    assert created.status_code == 201, created.text
    cleaned = created.json()
    assert cleaned["id"] != original["id"]
    assert cleaned["row_count"] == 3
    assert cleaned["duplicate_rows"] == 0
    assert api.get(f"/datasets/{original['id']}/original").content == source
    assert api.get(f"/datasets/{original['id']}").json()["row_count"] == 4
    cleaned_sum = api.post(f"/datasets/{cleaned['id']}/analyze", json={"group_by": "segment", "metric": "value", "operation": "sum"})
    assert cleaned_sum.status_code == 200
    assert cleaned_sum.json()["rows"] == [{"group": "A", "value": 10}, {"group": "B", "value": 5}]
    follow_up = api.post(f"/datasets/{cleaned['id']}/workflow", json={"question": "Compare segments", "steps": [{"tool": "group_and_aggregate", "parameters": {"group_by": "segment", "metric": "value", "operation": "sum"}}]})
    assert follow_up.status_code == 200, follow_up.text
    assert all(item["provenance"]["dataset_id"] == cleaned["id"] for item in follow_up.json()["evidence"])
