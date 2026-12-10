"""Kiem thu results/parse_results.py voi file JSON mau theo dinh dang --summary-export cua k6."""

import importlib.util
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "moc_3_120000.json"

_spec = importlib.util.spec_from_file_location("parse_results", ROOT / "results" / "parse_results.py")
pr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr)


@pytest.mark.parametrize(
    "filename, expected",
    [
        ("moc_4_210616.json", 4),
        ("results/moc_0_093012.json", 0),
        ("MOC_2_101010.json", 2),
        ("ket_qua_khac.json", 999),
    ],
)
def test_extract_moc_number(filename, expected):
    assert pr.extract_moc_number(filename) == expected


def test_parse_k6_json_reads_core_metrics():
    row = pr.parse_k6_json(str(FIXTURE))

    assert row["Mốc"] == "Mốc 3 (PgBouncer & DB Tuning)"
    assert row["File nguồn"] == "moc_3_120000.json"
    assert row["p(95) Tổng (ms)"] == pytest.approx(2960.84)
    assert row["p(95) Hợp lệ (ms)"] == pytest.approx(2900.12)
    assert row["Trung vị med (ms)"] == pytest.approx(800.25)
    assert row["Thông lượng (req/s)"] == pytest.approx(80.123)
    assert row["Tổng Request"] == 10000
    assert row["Đăng nhập OK"] == 300
    assert row["Nộp bài OK"] == 280
    assert row["Tỷ lệ lỗi HTTP (%)"] == pytest.approx(2.5)
    assert row["Check Pass (%)"] == pytest.approx(100.0)


def test_parse_k6_json_missing_metrics_defaults_to_zero(tmp_path):
    empty = tmp_path / "moc_1_000000.json"
    empty.write_text("{}", encoding="utf-8")

    row = pr.parse_k6_json(str(empty))

    assert row["Mốc"] == "Mốc 1 (App & Logstore Tuning)"
    assert row["p(95) Tổng (ms)"] == 0
    assert row["Nộp bài OK"] == 0
    assert row["Tỷ lệ lỗi HTTP (%)"] == 0


def test_main_averages_runs_per_moc(tmp_path, monkeypatch, capsys):
    # main() doc va ghi trong thu muc chua script: tro __file__ sang thu muc tam
    monkeypatch.setattr(pr, "__file__", str(tmp_path / "parse_results.py"))

    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    shutil.copy(FIXTURE, tmp_path / "moc_3_120000.json")
    data["metrics"]["http_req_duration"]["p(95)"] = 3039.16
    (tmp_path / "moc_3_130000.json").write_text(json.dumps(data), encoding="utf-8")
    (tmp_path / "moc_0_110000.json").write_text("{}", encoding="utf-8")
    (tmp_path / "hong.json").write_text("{khong phai json", encoding="utf-8")

    pr.main()

    out = capsys.readouterr().out
    assert "Bỏ qua file hong.json" in out

    avg = pd.read_excel(tmp_path / "tong_hop_hieu_nang.xlsx", sheet_name="TrungBinhTheoMoc")
    assert list(avg["Mốc"]) == ["Mốc 0 (Baseline)", "Mốc 3 (PgBouncer & DB Tuning)"]

    moc3 = avg[avg["Mốc"].str.startswith("Mốc 3")].iloc[0]
    assert moc3["Số lần đo"] == 2
    assert moc3["p(95) Tổng (ms)"] == pytest.approx(3000.0)

    detail = pd.read_excel(tmp_path / "tong_hop_hieu_nang.xlsx", sheet_name="ChiTietTungLanDo")
    assert len(detail) == 3
    assert (tmp_path / "tong_hop_hieu_nang.md").exists()


def test_main_without_json_files(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(pr, "__file__", str(tmp_path / "parse_results.py"))

    pr.main()

    assert "Không tìm thấy file .json" in capsys.readouterr().out
    assert not (tmp_path / "tong_hop_hieu_nang.xlsx").exists()
