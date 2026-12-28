"""Thư viện của phần web đã vá lỗ hổng (bản 5.3.91), và bộ cập nhật nhận ra khi chỉ mục `overrides` đổi."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parents[1]
VPS = GOC / "deploy" / "windows-vps"

# Bản thấp nhất đã vá, theo cảnh báo GitHub ngày 28/12/2026. Khoá là (gói, nhánh số lớn).
DA_VA = {
    ("ws", 8): (8, 23, 2),
    ("semver", 5): (5, 7, 3), ("semver", 6): (6, 3, 2), ("semver", 7): (7, 8, 6),
    ("cross-spawn", 6): (6, 0, 8), ("cross-spawn", 7): (7, 1, 1),
    ("vite", 8): (8, 3, 7), ("fast-xml-parser", 5): (5, 12, 1), ("protobufjs", 8): (8, 7, 3),
}


def test_tep_khoa_chi_co_ban_da_va() -> None:
    goi = json.loads((GOC / "pixel-office" / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    thay = set()
    for duong, tin in goi.items():
        ten = duong.rsplit("node_modules/", 1)[-1]
        so = re.match(r"(\d+)\.(\d+)\.(\d+)", str(tin.get("version") or ""))
        if so is None or (ten, int(so[1])) not in DA_VA:
            continue
        thay.add(ten)
        assert tuple(map(int, so.groups())) >= DA_VA[(ten, int(so[1]))], (duong, tin["version"])
    assert {"ws", "semver", "cross-spawn", "vite"} <= thay


@pytest.mark.skipif(sys.platform != "win32" or shutil.which("powershell") is None, reason="PowerShell 5.1")
def test_doi_rieng_overrides_thi_may_khach_cai_lai_thu_vien(tmp_path: Path) -> None:
    """Chỉ so `dependencies` thì lần vá chỉ đổi `overrides` không bao giờ tới máy khách: nó dùng lại node_modules cũ."""
    ma = (VPS / "cap-nhat.ps1").read_text(encoding="utf-8-sig")
    chung = (VPS / "_common.ps1").read_text(encoding="utf-8-sig")
    ham = [re.search(rf"(?ms)^function {ten}\b.*?^}}\r?\n", nguon)[0] for ten, nguon in (("Get-SafeProp", chung), ("Get-ThuVienNode", ma))]
    goc = {"version": "1", "dependencies": {"fastify": "^5.8.5"}, "overrides": {"ws": "^8.23.1", "a": {"ajv": "^6"}}}
    ban = {
        "cu": goc,
        "chi-doi-so": {**goc, "version": "2"},
        "doi-overrides": {**goc, "overrides": {"ws": "^8.23.2", "a": {"ajv": "^6"}}},
        "doi-long": {**goc, "overrides": {"ws": "^8.23.1", "a": {"ajv": "^7"}}},
        "doi-deps": {**goc, "dependencies": {"fastify": "^5.9.0"}},
        "khong-overrides": {k: v for k, v in goc.items() if k != "overrides"},
    }
    for ten, noi_dung in ban.items():
        (tmp_path / f"{ten}.json").write_text(json.dumps(noi_dung), encoding="utf-8")
    kich = tmp_path / "thu.ps1"
    kich.write_text(
        "\n".join(ham) + f"\nGet-ChildItem -LiteralPath '{tmp_path}' -Filter *.json | ForEach-Object "
        "{ '{0}={1}' -f $_.BaseName, (Get-ThuVienNode $_.FullName) }\n",
        encoding="utf-8-sig",
    )
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(kich)],
        capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
    )
    assert r.returncode == 0, r.stderr
    ra = dict(d.split("=", 1) for d in r.stdout.splitlines() if "=" in d)
    assert ra["chi-doi-so"] == ra["cu"], "chỉ đổi số bản thì dùng lại thư viện, không cần mạng"
    assert len({ra[k] for k in ("cu", "doi-overrides", "doi-long", "doi-deps", "khong-overrides")}) == 5
