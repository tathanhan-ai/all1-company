"""Máy cài mới vẫn phải tìm được theo nghĩa trong bộ nhớ (bản 5.3.89).

`tokenizers` 1.0 bỏ `enable_padding` và `enable_truncation`. `get_shared_embedder` nuốt lỗi nạp mô hình để văn phòng vẫn chạy,
nên máy cài mới sau 15/12/2026 chỉ còn tìm theo chữ mà không ai biết.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]


def test_pyproject_chan_tokenizers_1() -> None:
    goi = tomllib.loads((GOC / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["neural"]
    dong = [g for g in goi if g.startswith("tokenizers")]
    assert dong == ["tokenizers>=0.20.0,<1"]


def test_thu_vien_dang_cai_co_du_ham_ma_bo_nho_goi() -> None:
    from tokenizers import Tokenizer

    ma = (GOC / "src/ai_office/memory_store.py").read_text(encoding="utf-8")
    goi = set(re.findall(r"self\.tokenizer\.(\w+)\(", ma))
    assert {"enable_padding", "enable_truncation", "encode_batch"} <= goi
    assert [t for t in sorted(goi) if not hasattr(Tokenizer, t)] == []


def test_bo_cai_nhan_ra_may_dang_loi() -> None:
    """Thiếu dòng này thì bộ cài thấy `sqlite_vec`, `onnxruntime` có đủ rồi bỏ qua, máy đang lỗi cài lại vẫn lỗi."""
    for tep in ("cai-dat.ps1", "cai-dat.sh"):
        ma = (GOC / "deploy/windows-vps" / tep).read_text(encoding="utf-8-sig")
        kiem = ma[ma.index("import ai_office, yaml, fastapi"):]
        kiem = kiem[: kiem.index("is_relative_to(root)")]
        assert "from tokenizers import Tokenizer; Tokenizer.enable_padding" in kiem, tep
