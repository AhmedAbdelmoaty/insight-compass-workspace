from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from backend.app import main


def test_export_preserves_original_and_does_not_activate_formulas(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    api = TestClient(main.app)
    source = b"label,value\n=2+2,4\n+SUM(1),5\n"
    dataset_id = api.post("/datasets", files={"file": ("source.csv", source)}).json()["id"]
    response = api.get(f"/datasets/{dataset_id}/export.xlsx")
    assert response.status_code == 200
    book = load_workbook(BytesIO(response.content), data_only=False)
    assert book["Data"]["A2"].value == "=2+2"
    assert book["Data"]["A2"].data_type == "s"
    assert book["Data"]["B3"].value == 5
    assert book["Summary"]["B3"].value == 2
    assert api.get(f"/datasets/{dataset_id}/original").content == source


def test_analytical_report_matches_calculations_and_keeps_text_inert(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    api = TestClient(main.app)
    source = b"segment,amount,date\n=HYPERLINK(1),10,2024-01-01\n=HYPERLINK(1),20,2024-01-02\nB,5,2024-02-01\nB,5,2024-02-02\n"
    dataset_id = api.post("/datasets", files={"file": ("source.csv", source)}).json()["id"]
    response = api.post(f"/datasets/{dataset_id}/report.xlsx", json={"metric": "amount", "group_by": "segment", "date_column": "date", "include_data": True})
    assert response.status_code == 200
    book = load_workbook(BytesIO(response.content), data_only=False)
    assert {"Overview", "Data quality", "Group summary", "Monthly trend", "Computed insights", "Parsed data"} <= set(book.sheetnames)
    assert book["Overview"]["B9"].value == 40
    assert book["Group summary"]["B2"].value == 30
    assert book["Monthly trend"]["B3"].value == 10
    assert book["Parsed data"]["A2"].data_type == "s"
    assert book["Parsed data"]["A2"].value == "=HYPERLINK(1)"
    assert api.get(f"/datasets/{dataset_id}/original").content == source
    assert api.post(f"/datasets/{dataset_id}/report.xlsx", json={"metric": "segment"}).status_code == 422
