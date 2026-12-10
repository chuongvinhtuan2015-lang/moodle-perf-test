"""Kiem tra cac tep ma script do va Docker Compose tham chieu deu ton tai trong repo."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUN_TEST = (ROOT / "run_test.ps1").read_text(encoding="utf-8-sig")
COMPOSE = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")

# Cac duong dan dang .\configs\... hoac .\k6\... trong run_test.ps1
# (bo qua backups\ vi hai tep .sql duoc tai rieng tu GitHub Releases)
PS_PATHS = sorted(set(re.findall(r"\.\\((?:configs|k6)\\[\w\\.\-]+)", RUN_TEST)))

# Cac tep cau hinh mount vao container: - ./configs/...:/duong/dan
COMPOSE_PATHS = sorted(set(re.findall(r"-\s+\./([\w/.\-]+):", COMPOSE)))


def test_found_paths_to_check():
    assert len(PS_PATHS) >= 6
    assert COMPOSE_PATHS


@pytest.mark.parametrize("rel", PS_PATHS)
def test_run_test_references_exist(rel):
    assert (ROOT / rel.replace("\\", "/")).is_file(), f"run_test.ps1 tham chieu {rel} nhung khong co"


@pytest.mark.parametrize("rel", COMPOSE_PATHS)
def test_compose_mounts_exist(rel):
    assert (ROOT / rel).is_file(), f"docker-compose.yml mount {rel} nhung khong co"


def test_backup_files_listed_in_fetch_script():
    fetch = (ROOT / "scripts" / "fetch_backups.ps1").read_text(encoding="utf-8")
    for name in re.findall(r"backups\\(\w+\.sql)", RUN_TEST):
        assert f'"{name}"' in fetch, f"{name} chua co trong scripts/fetch_backups.ps1"


def test_k6_users_match_students_csv():
    script = (ROOT / "k6" / "quiz_load_test.js").read_text(encoding="utf-8")
    pool = int(re.search(r"%\s*(\d+)\)\s*\+\s*1", script).group(1))

    rows = (ROOT / "k6" / "students.csv").read_text(encoding="utf-8-sig").strip().splitlines()[1:]
    usernames = {r.split(",")[0] for r in rows}

    assert {f"student{i}" for i in range(1, pool + 1)} <= usernames
