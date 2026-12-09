"""Định dạng tiền cho lời nói với chủ (đơn vị nhỏ nhất của ISO 4217, lưu int)."""

from __future__ import annotations

SO_MU: dict[str, int] = {"VND": 0, "USD": 2, "EUR": 2, "THB": 2, "JPY": 0, "KRW": 0, "IDR": 0}


def _nhom_nghin(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def viet(so: int, tien_te: str) -> str:
    """viet(300000, "VND") -> "300.000đ"; viet(1250, "USD") -> "12,50 USD"."""
    ma = (tien_te or "").upper()
    mu = SO_MU.get(ma, 2)
    dau = "-" if so < 0 else ""
    tri = abs(int(so))
    if mu == 0:
        chuoi = _nhom_nghin(tri)
    else:
        chia = 10**mu
        chuoi = f"{_nhom_nghin(tri // chia)},{tri % chia:0{mu}d}"
    if ma == "VND":
        return f"{dau}{chuoi}đ"
    return f"{dau}{chuoi} {ma}"
