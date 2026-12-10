"""Small end-to-end API fixtures for the conversation's dataset workflow."""

from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from backend.app import main
from backend.app.ai_provider import ProviderReply


def _api(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STORE_ROOT", tmp_path)
    return TestClient(main.app)


def test_clean_csv_analysis_and_follow_up(tmp_path, monkeypatch):
    api = _api(tmp_path, monkeypatch)
    upload = api.post("/datasets", files={"file": ("sales.csv", b"segment,sales\nNorth,10\nNorth,20\nSouth,5\n")})
    assert upload.status_code == 201
    dataset_id = upload.json()["id"]
    first = api.post(f"/datasets/{dataset_id}/workflow", json={"question": "Analyze this dataset."})
    assert first.status_code == 200
    data = first.json()
    assert data["ai_status"] == "local_only"
    assert [row["value"] for item in data["evidence"] if item["tool"] == "group_and_aggregate" for row in item["result"]["groups"]] == [30, 5]
    assert data["story"]["chart_specs"][0]["type"] == "bar"
    second = api.post(f"/datasets/{dataset_id}/workflow", json={"question": "Compare the segments", "previous_questions": ["Analyze this dataset."]})
    assert second.status_code == 200
    assert any(item["tool"] == "group_and_aggregate" for item in second.json()["evidence"])


def test_excel_header_below_title_workflow(tmp_path, monkeypatch):
    api = _api(tmp_path, monkeypatch)
    book = Workbook()
    sheet = book.active
    sheet.append(["Monthly sales report"])
    sheet.append(["Prepared for leadership"])
    sheet.append([])
    sheet.append(["segment", "sales"])
    sheet.append(["A", 2])
    sheet.append(["B", 4])
    payload = BytesIO()
    book.save(payload)
    upload = api.post("/datasets", files={"file": ("report.xlsx", payload.getvalue())})
    assert upload.status_code == 201
    assert upload.json()["structure"]["header_row"] == 4
    analysis = api.post(f"/datasets/{upload.json()['id']}/workflow", json={"question": "Analyze this dataset."})
    assert analysis.status_code == 200
    assert any(item["tool"] == "group_and_aggregate" and item["result"]["groups"][0]["value"] == 4 for item in analysis.json()["evidence"])


def test_missing_outlier_and_confirmed_clean_copy(tmp_path, monkeypatch):
    api = _api(tmp_path, monkeypatch)
    source = b"segment,sales\nA,10\nA,11\nA,12\nA,13\nA,1000\nA,10\nA,\n"
    upload = api.post("/datasets", files={"file": ("mixed.csv", source)})
    assert upload.status_code == 201
    dataset_id = upload.json()["id"]
    assert upload.json()["missing_cells"] == 1
    analysis = api.post(f"/datasets/{dataset_id}/workflow", json={"question": "Analyze this dataset."}).json()
    quality = next(item for item in analysis["evidence"] if item["tool"] == "check_data_quality")
    outliers = next(item for item in analysis["evidence"] if item["tool"] == "detect_outliers")
    assert quality["result"]["duplicate_rows"] == 1
    assert outliers["result"]["outlier_count"] == 1
    assert any(spec["type"] == "box" for spec in analysis["story"]["chart_specs"])
    preview = api.post(f"/datasets/{dataset_id}/tools", json={"tool": "clean_dataset", "parameters": {"drop_duplicates": True, "drop_missing_in": []}})
    assert preview.status_code == 200
    assert preview.json()["result"]["rows_after"] == 6
    exported = api.post(f"/datasets/{dataset_id}/cleaned.xlsx", json={"parameters": {"drop_duplicates": True, "drop_missing_in": []}, "expected_rows_after": 6, "confirm": True, "reason": "Confirmed exact duplicate removal"})
    assert exported.status_code == 200
    cleaned = load_workbook(BytesIO(exported.content), read_only=True)
    assert cleaned["Cleaned data"].max_row == 7
    assert cleaned["Cleaning summary"]["B8"].value == "Confirmed exact duplicate removal"
    assert api.get(f"/datasets/{dataset_id}/original").content == source


def test_arabic_assumptions_and_dashboard_chart_plan(tmp_path, monkeypatch):
    api = _api(tmp_path, monkeypatch)
    source = b"segment,sales,date\nNorth,10,2024-01-02\nSouth,20,2024-02-02\n"
    upload = api.post("/datasets", files={"file": ("timeline.csv", source)})
    assert upload.status_code == 201
    result = api.post(f"/datasets/{upload.json()['id']}/workflow", json={"question": "اعرض لوحة تحليل", "language": "ar"})
    assert result.status_code == 200
    output = result.json()
    assert [item["type"] for item in output["story"]["chart_specs"]] == ["bar", "line"]
    assert next(item for item in output["evidence"] if item["tool"] == "calculate_kpis")["result"]["sum"] == 30
    assert output["assumptions"] and all(any("\u0600" <= character <= "\u06ff" for character in text) for text in output["assumptions"])


def test_scatter_uses_real_complete_pairs(tmp_path, monkeypatch):
    api = _api(tmp_path, monkeypatch)
    upload = api.post("/datasets", files={"file": ("pairs.csv", b"spend,revenue\n1,2\n2,4\n3,6\n4,\n")})
    assert upload.status_code == 201
    result = api.post(f"/datasets/{upload.json()['id']}/workflow", json={"question": "Show the relationship between these metrics"})
    assert result.status_code == 200
    output = result.json()
    correlation = next(item for item in output["evidence"] if item["tool"] == "analyze_correlation")
    assert correlation["result"]["pearson_r"] == 1
    assert correlation["result"]["points"] == [{"x": 1, "y": 2}, {"x": 2, "y": 4}, {"x": 3, "y": 6}]
    assert any(spec["type"] == "scatter" for spec in output["story"]["chart_specs"])


def test_conversation_cleaning_dashboard_and_followup_with_provider_double(tmp_path, monkeypatch):
    api = _api(tmp_path, monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-key")
    monkeypatch.setenv("ANALYST_AI_MODEL", "fixture-model")

    class Provider:
        async def complete(self, request):
            if request.allow_tool:
                return ProviderReply(tool_calls=[
                    {"tool": "calculate_kpis", "first_field": "Revenue"},
                    {"tool": "group_and_aggregate", "first_field": "Revenue", "group_field": "Region", "operation": "sum"},
                    {"tool": "analyze_trends", "first_field": "Revenue", "date_field": "Date", "operation": "sum", "period": "month"},
                ])
            return ProviderReply(answer="ارتفعت الإيرادات في الشمال." if request.context["language"] == "ar" else "North has the highest revenue.")

    monkeypatch.setattr(main, "GeminiProvider", Provider)
    source = b"Invoice ID,Region,Revenue,Date\n1,North,10,2024-01-01\n2,South,20,2024-01-02\n3,North,30,2024-02-01\n3,North,30,2024-02-01\n4,South,,2024-02-03\n"
    uploaded = api.post("/datasets", files={"file": ("sales.csv", source)})
    assert uploaded.status_code == 201
    dataset_id = uploaded.json()["id"]
    assert uploaded.json()["duplicate_rows"] == 1
    analysis = api.post(f"/datasets/{dataset_id}/workflow", json={"question": "Analyze the sales dataset completely", "consent_external_ai": True, "share_column_names": True}).json()
    assert analysis["ai_status"] == "responded"
    assert analysis["evidence"][2]["result"]["sum"] == 90
    assert {item["type"] for item in analysis["story"]["chart_specs"]} == {"bar", "line"}
    preview = api.post(f"/datasets/{dataset_id}/tools", json={"tool": "clean_dataset", "parameters": {"drop_duplicates": True, "drop_missing_in": ["Revenue"]}}).json()
    assert preview["result"]["rows_after"] == 3
    downloaded = api.post(f"/datasets/{dataset_id}/cleaned.xlsx", json={"parameters": {"drop_duplicates": True, "drop_missing_in": ["Revenue"]}, "expected_rows_after": 3, "confirm": True})
    assert downloaded.status_code == 200
    assert load_workbook(BytesIO(downloaded.content), read_only=True)["Cleaned data"].max_row == 4
    followup = api.post(f"/datasets/{dataset_id}/workflow", json={"question": "وماذا تعني هذه النتائج؟", "previous_questions": ["Analyze the sales dataset completely"], "language": "en", "consent_external_ai": True, "share_column_names": True}).json()
    assert followup["ai_status"] == "responded"
    assert followup["ai_answer"] == "ارتفعت الإيرادات في الشمال."
    assert api.get(f"/datasets/{dataset_id}/original").content == source
