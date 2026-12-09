import os

import pytest

from ai_office.quang_cao.khoa import (
    doc_token,
    khoa_ky,
    kiem_ky,
    ky,
    luu_token,
    thu_muc,
    xoa_token,
)

dpapi = pytest.mark.skipif(os.name != "nt", reason="DPAPI chỉ có trên Windows")


@dpapi
def test_token_roundtrip_is_encrypted():
    ten = luu_token("all1", 1, "EAAG-bi-mat-123")
    assert ten == "all1-1.bin"
    raw = (thu_muc() / ten).read_bytes()
    assert b"EAAG-bi-mat-123" not in raw
    assert doc_token(ten) == "EAAG-bi-mat-123"
    xoa_token(ten)
    assert not (thu_muc() / ten).exists()


@dpapi
def test_token_name_cannot_escape_folder():
    for xau in ("../x.bin", "a/b.bin", "a\\b.bin", ".."):
        with pytest.raises(ValueError):
            doc_token(xau)
        with pytest.raises(ValueError):
            xoa_token(xau)


@dpapi
def test_corrupt_file_error_has_no_token():
    ten = luu_token("all1", 2, "EAAG-bi-mat-456")
    (thu_muc() / ten).write_bytes(b"hong")
    with pytest.raises(RuntimeError) as e:
        doc_token(ten)
    assert "EAAG" not in str(e.value)


def test_signature_checks_body_path_and_clock():
    h = ky("POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1000)
    assert h.startswith("1000.")
    assert kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1100)
    assert kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1120)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-2", b'{"a":1}', 1100)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":2}', 1100)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 1121)
    assert not kiem_ky(h, "POST", "/api/v5/qc/de-nghi/QC-1", b'{"a":1}', 879)


def test_malformed_header_is_false():
    for h in ("", "abc", "x.y", "1000.", ".abc", "1000.zz.zz", "1000.é"):
        assert kiem_ky(h, "POST", "/p", b"", 1000) is False


def test_key_created_once_and_reused():
    k1 = khoa_ky()
    assert len(k1) == 32
    assert khoa_ky() == k1


@pytest.mark.parametrize("noi_dung", [b"", b"ngan", b"x" * 31])
def test_short_signing_key_is_refused(noi_dung):
    """M1: tệp khoá ký ngắn hơn 32 byte là hỏng, không được dùng để ký hay kiểm."""
    khoa_ky()
    tep = thu_muc().parent / "ky-chu.key"
    tep.write_bytes(noi_dung)
    with pytest.raises(RuntimeError, match="Khoá ký hỏng"):
        khoa_ky()
    with pytest.raises(RuntimeError):
        ky("POST", "/p", b"", 1000)
    assert tep.read_bytes() == noi_dung  # không tự ghi đè khoá
