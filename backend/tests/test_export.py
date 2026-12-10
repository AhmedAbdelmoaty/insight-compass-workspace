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
