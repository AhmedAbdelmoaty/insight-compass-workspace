from datetime import datetime
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi.testclient import TestClient
from openpyxl import Workbook

from backend.app import main


def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    return TestClient(main.app)


def test_csv_profile_and_grounded_grouped_analysis(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    source = b"segment,value\nA,10\nA,20\nB,5\nB,\nB,5\n"
    response = api.post("/datasets", files={"file": ("sample.csv", source, "text/csv")})
    assert response.status_code == 201
    data = response.json()
    assert (data["row_count"], data["column_count"], data["missing_cells"], data["duplicate_rows"]) == (5, 2, 1, 1)
    assert data["columns"][1]["mean"] == 10
    dataset_id = data["id"]
    assert api.get(f"/datasets/{dataset_id}/original").content == source
    result = api.post(f"/datasets/{dataset_id}/analyze", json={"group_by": "segment", "metric": "value", "operation": "sum"})
    assert result.status_code == 200
    assert result.json()["rows"] == [{"group": "A", "value": 30}, {"group": "B", "value": 10}]
    assert result.json()["used_rows"] == 4
    counts = api.post(f"/datasets/{dataset_id}/analyze", json={"group_by": "segment", "operation": "count"})
    assert counts.json()["rows"] == [{"group": "B", "value": 3}, {"group": "A", "value": 2}]
    assert api.post(f"/datasets/{dataset_id}/analyze", json={"group_by": "unknown", "operation": "count"}).status_code == 422


def test_excel_style_csv_delimiter_and_long_filename(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    source = "Region;Sales\r\nNorth;120\r\nSouth;80\r\n".encode("utf-16")
    response = api.post("/datasets", files={"file": ("x" * 190 + ".csv", source)})
    assert response.status_code == 201
    summary = response.json()
    assert [column["name"] for column in summary["columns"]] == ["Region", "Sales"]
    assert summary["columns"][1]["mean"] == 100
    assert api.get(f"/datasets/{summary['id']}/original").content == source


def test_xlsx_sheet_selection_and_rejection(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    book = Workbook()
    book.active.title = "First"
    book.active.append(["item", "amount"])
    book.active.append(["A", 2])
    second = book.create_sheet("Second")
    second.append(["item", "amount"])
    second.append(["B", 7])
    payload = BytesIO()
    book.save(payload)
    source = payload.getvalue()
    response = api.post("/datasets", files={"file": ("book.xlsx", source)})
    assert response.status_code == 201
    data = response.json()
    assert data["sheets"] == ["First", "Second"]
    second_profile = api.get(f"/datasets/{data['id']}", params={"sheet": "Second"})
    assert second_profile.json()["preview"] == [["B", 7]]
    assert api.get(f"/datasets/{data['id']}", params={"sheet": "Other"}).status_code == 422
    assert api.post("/datasets", files={"file": ("bad.xlsx", b"not an XLSX")}).status_code == 422
    assert api.post("/datasets", files={"file": ("old.xls", b"data")}).status_code == 415
    assert api.get("/datasets/..%2F..%2Fetc").status_code in {404, 405}


def test_upload_limit_and_invalid_headers(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    too_large = b"a" * (main.MAX_UPLOAD_BYTES + 1)
    assert api.post("/datasets", files={"file": ("large.csv", too_large)}).status_code == 413
    duplicate = api.post("/datasets", files={"file": ("duplicate.csv", b"x,x\n1,2\n")})
    assert duplicate.status_code == 201
    assert [column["name"] for column in duplicate.json()["columns"]] == ["x", "x (2)"]
    assert api.post("/datasets", files={"file": ("infinite.csv", b"value\n1\ninf\n")}).status_code == 422
    assert len(list(tmp_path.iterdir())) == 1


def test_header_below_report_title_and_best_worksheet(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    book = Workbook()
    cover = book.active
    cover.title = "Cover"
    cover.append(["Quarterly report"])
    cover.append(["Owner", "Internal"])
    data = book.create_sheet("Transactions")
    data.append(["Sales report"])
    data.append(["Period", "2024"])
    data.append([])
    data.append(["Region", "Revenue", "Date"])
    data.append(["North", 10, datetime(2024, 1, 2)])
    data.append(["South", 20, datetime(2024, 1, 3)])
    payload = BytesIO()
    book.save(payload)
    response = api.post("/datasets", files={"file": ("report.xlsx", payload.getvalue())})
    assert response.status_code == 201
    profile = response.json()
    assert profile["sheet"] == "Transactions"
    assert [column["name"] for column in profile["columns"]] == ["Region", "Revenue", "Date"]
    assert profile["structure"]["header_row"] == 4
    assert profile["row_count"] == 2
    assert profile["columns"][1]["mean"] == 15


def test_unnamed_leading_csv_column_is_visible(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    response = api.post("/datasets", files={"file": ("indexed.csv", b",fare\n0,7.25\n1,11.75\n")})
    assert response.status_code == 201
    assert response.json()["columns"][0]["name"] == "Unnamed 1"
    assert response.json()["warnings"][0] == {"kind": "unnamed_header", "column": "Unnamed 1", "count": 1}
    assert response.json()["columns"][1]["mean"] == 9.5


def test_dates_and_leading_zero_codes_are_not_converted_to_numbers(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    csv_response = api.post("/datasets", files={"file": ("codes.csv", b"code,date,value\n0012,2024-01-02,5\n0034,2024-01-03,7\n")})
    assert csv_response.status_code == 201
    profile = csv_response.json()
    assert [column["type"] for column in profile["columns"]] == ["text", "date", "number"]
    assert profile["preview"][0][0] == "0012"

    book = Workbook()
    book.active.append(["when", "amount"])
    book.active.append([datetime(2024, 1, 2), 5])
    payload = BytesIO()
    book.save(payload)
    xlsx_response = api.post("/datasets", files={"file": ("dates.xlsx", payload.getvalue())})
    assert xlsx_response.status_code == 201
    assert xlsx_response.json()["columns"][0]["type"] == "date"


def test_workbook_expansion_limit_and_local_host_boundary(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    payload = BytesIO()
    with ZipFile(payload, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "x" * 200)
    monkeypatch.setattr(main, "MAX_UNCOMPRESSED_BYTES", 100)
    assert api.post("/datasets", files={"file": ("expanded.xlsx", payload.getvalue())}).status_code == 422
    assert api.get("/health", headers={"host": "public.example"}).status_code == 400


def test_user_requested_deletion_is_limited_to_one_dataset(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch)
    first = api.post("/datasets", files={"file": ("first.csv", b"value\n1\n")}).json()["id"]
    second = api.post("/datasets", files={"file": ("second.csv", b"value\n2\n")}).json()["id"]
    assert api.delete(f"/datasets/{first}").status_code == 204
    assert api.get(f"/datasets/{first}").status_code == 404
    assert api.get(f"/datasets/{second}").status_code == 200
    assert api.delete("/datasets/not-a-uuid").status_code == 404
