"""Các đoạn mã `javascript_tool` đã duyệt cho trình soạn Business Suite, và cách hook nhận ra chúng.

Hook Chrome (`office_hook.handle_chrome_tool`) chỉ cho vai Đăng bài chạy:

* bốn đoạn cố định `DOAN_CHAN`, `DOAN_DOC`, `DOAN_NAP_PHAN`, `DOAN_AN_O`, so bằng mã băm của văn bản đã chuẩn hoá (`ma_bam_doan_ma`);
* đoạn ghép `khuon_doan_ghep(sha256, duoi)` mà `doc_doan_ghep` nhận ra (dựng lại từ hai tham số rồi so mã băm), và chỉ
  khi `sha256` là mã băm của một tệp trong lượt hẹn giờ đã duyệt.

Đoạn chặn lấy từ thử thật 08/12/2026 (research_notes: thu_that_08-12-2026.md), thêm bước gỡ nhãn các ô cũ để
`find "vpai-file-input"` chỉ trả về ô mới nhất. Đường chia phần (nạp phần, ghép, kiểm SHA-256, gắn bằng DataTransfer)
lấy từ thử thật 10/12/2026 trên trình soạn thước phim: tệp 33.646.524 byte, 4 phần, mã băm khớp, Business Suite nhận tệp.
"""

from __future__ import annotations

import hashlib
import re

DOAN_CHAN = r"""(() => {
  if (window.__vpai) return 'already';
  window.__vpai = { captured: [], events: [] };
  const keep = (el, how) => {
    window.__vpai.events.push(how + ':' + (document.contains(el) ? 'inDom' : 'detached') + ':' + el.accept);
    window.__vpai.captured.forEach((old) => {
      if (old !== el) { old.removeAttribute('aria-label'); old.removeAttribute('data-vpai'); }
    });
    if (!window.__vpai.captured.includes(el)) window.__vpai.captured.push(el);
    el.setAttribute('aria-label', 'vpai-file-input');
    el.setAttribute('data-vpai', '1');
    if (!document.contains(el)) {
      el.style.cssText = 'position:fixed;left:8px;bottom:8px;width:220px;height:32px;opacity:1;z-index:2147483647;display:block;background:#ffd;';
      document.body.appendChild(el);
    } else { el.style.display = 'block'; el.style.opacity = '1'; }
  };
  const origClick = HTMLInputElement.prototype.click;
  HTMLInputElement.prototype.click = function () {
    if (this.type === 'file') { keep(this, 'click'); return; }
    return origClick.apply(this, arguments);
  };
  const origPicker = HTMLInputElement.prototype.showPicker;
  if (origPicker) HTMLInputElement.prototype.showPicker = function () {
    if (this.type === 'file') { keep(this, 'showPicker'); return; }
    return origPicker.apply(this, arguments);
  };
  window.addEventListener('click', (e) => {
    const t = e.target;
    if (t && t.tagName === 'INPUT' && t.type === 'file') { e.preventDefault(); keep(t, 'event'); }
  }, true);
  return 'installed';
})()"""

DOAN_DOC = "({events: window.__vpai.events, n: window.__vpai.captured.length})"

# Ô tệp tạm để nhận từng phần (mỗi lần file_upload một phần); gọi lại thì xoá mảng cũ, dùng lại ô cũ.
DOAN_NAP_PHAN = r"""(() => {
  window.__vpaiPhan = [];
  let el = document.querySelector('input[data-vpai-phan]');
  if (!el) {
    el = document.createElement('input');
    el.type = 'file';
    el.setAttribute('data-vpai-phan', '1');
    el.style.cssText = 'position:fixed;left:240px;bottom:8px;width:220px;height:32px;opacity:1;z-index:2147483647;display:block;background:#dff;';
    el.addEventListener('change', () => {
      for (const f of el.files) window.__vpaiPhan.push(f);
    });
    document.body.appendChild(el);
  }
  el.setAttribute('aria-label', 'vpai-phan-input');
  el.value = '';
  return 'ready';
})()"""

# Giấu hai ô tệp tạm sau khi tệp đã lên trình soạn, và ngay trước khi bấm Schedule. Hai ô nằm cố định ở đáy trái màn hình
# (z-index cao nhất): cửa sổ Chrome hẹp (VPS all1 rộng 543 px) thì chúng đè lên nút Schedule ở đáy trình soạn, cú bấm
# rơi vào ô tệp và bị đoạn chặn nuốt (11/12/2026, T1207-06: bấm Schedule, trang đứng ở bước Share). Chạy lại vô hại.
DOAN_AN_O = r"""(() => {
  const ds = document.querySelectorAll('input[data-vpai], input[data-vpai-phan]');
  ds.forEach((el) => { el.style.display = 'none'; el.style.pointerEvents = 'none'; });
  return 'hidden:' + ds.length;
})()"""

# Đuôi tệp (chữ thường, không dấu chấm) mà đoạn ghép biết loại MIME; tệp lớn hơn 9,5 MB phải thuộc danh sách này.
LOAI_THEO_DUOI: dict[str, str] = {
    "mp4": "video/mp4",
    "mov": "video/quicktime",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}

_SHA256 = re.compile(r"[0-9a-f]{64}")
_DONG_SHA = re.compile(r"const SHA = '([0-9a-f]{64})';")  # chỉ để lấy ứng viên; nhận hay không là do so cả đoạn

# Ghép các phần trong `__vpaiPhan` theo tên, kiểm đủ phần, kiểm SHA-256 trong trang, rồi gắn vào ô mới nhất mà DOAN_CHAN
# bắt (ô có data-vpai="1", không phải ô nạp phần). Sai thì trả {ok:false, ly_do} và không gắn gì.
_KHUON_GHEP = r"""(async () => {
  const SHA = '@SHA@';
  const TEN = '@TEN@';
  const LOAI = '@LOAI@';
  const theoTen = new Map();
  for (const f of (window.__vpaiPhan || [])) theoTen.set(f.name, f);
  window.__vpaiPhan = [];
  const phan = [...theoTen.values()].sort((a, b) => (a.name < b.name ? -1 : (a.name > b.name ? 1 : 0)));
  const dau = phan.length ? /^phan-(\d\d)-tren-(\d\d)\.bin$/.exec(phan[0].name) : null;
  if (!dau) return { ok: false, ly_do: 'thieu-phan', so_phan: phan.length };
  const tong = Number(dau[2]);
  if (phan.length !== tong) return { ok: false, ly_do: 'so-phan-khac', so_phan: phan.length, can: tong };
  for (let i = 0; i < tong; i++) {
    const ten = 'phan-' + String(i + 1).padStart(2, '0') + '-tren-' + dau[2] + '.bin';
    if (phan[i].name !== ten) return { ok: false, ly_do: 'thieu-phan', can: ten };
  }
  const tep = new File(phan, TEN, { type: LOAI });
  const bam = new Uint8Array(await crypto.subtle.digest('SHA-256', await tep.arrayBuffer()));
  const hex = Array.from(bam, (x) => x.toString(16).padStart(2, '0')).join('');
  if (hex !== SHA) return { ok: false, ly_do: 'ma-bam-khac' };
  const bat = (window.__vpai && window.__vpai.captured) || [];
  const o = bat.filter((x) => x.getAttribute('data-vpai') === '1' && !x.hasAttribute('data-vpai-phan')).pop();
  if (!o) return { ok: false, ly_do: 'chua-bat-o-tep' };
  const dt = new DataTransfer();
  dt.items.add(tep);
  o.files = dt.files;
  o.dispatchEvent(new Event('input', { bubbles: true }));
  o.dispatchEvent(new Event('change', { bubbles: true }));
  return { ok: true, co: tep.size };
})()"""


def ma_bam_doan_ma(text: str) -> str:
    """sha256 (hex) của đoạn mã đã chuẩn hoá: CRLF và CR thành LF, bỏ khoảng trắng cuối mỗi dòng, bỏ khoảng trắng hai đầu."""
    chuan = text.replace("\r\n", "\n").replace("\r", "\n")
    chuan = "\n".join(dong.rstrip() for dong in chuan.split("\n")).strip()
    return hashlib.sha256(chuan.encode("utf-8")).hexdigest()


MA_DA_DUYET: frozenset[str] = frozenset(
    {ma_bam_doan_ma(DOAN_CHAN), ma_bam_doan_ma(DOAN_DOC), ma_bam_doan_ma(DOAN_NAP_PHAN), ma_bam_doan_ma(DOAN_AN_O)}
)


def khuon_doan_ghep(sha256: str, duoi: str) -> str:
    """Đoạn ghép đã điền sẵn mã băm của tệp gốc và loại tệp theo đuôi (ValueError khi mã băm hay đuôi lạ).

    Tệp ghép tên `video.<duoi>` (mp4, mov) hoặc `anh.<duoi>` (ảnh); không đưa tên tệp thật vào mã.
    """
    if not isinstance(sha256, str) or not _SHA256.fullmatch(sha256):
        raise ValueError("sha256 phải là 64 ký tự hex chữ thường.")
    if duoi not in LOAI_THEO_DUOI:
        raise ValueError(f"Đuôi tệp {duoi!r} không ghép được; chỉ nhận {', '.join(LOAI_THEO_DUOI)}.")
    loai = LOAI_THEO_DUOI[duoi]
    ten = ("video." if loai.startswith("video/") else "anh.") + duoi
    return _KHUON_GHEP.replace("@SHA@", sha256).replace("@TEN@", ten).replace("@LOAI@", loai)


def doc_doan_ghep(text: str) -> tuple[str, str] | None:
    """(sha256, duoi) khi `text` đúng là một đoạn ghép do `khuon_doan_ghep` dựng (sau chuẩn hoá), ngược lại None.

    Chỉ lấy các ứng viên mã băm từ văn bản, rồi dựng lại đoạn ghép từ từng cặp (mã băm, đuôi) và so mã băm của cả đoạn:
    lệch một ký tự là không nhận.
    """
    if not isinstance(text, str):
        return None
    ung_vien = _DONG_SHA.search(text)
    if ung_vien is None:
        return None
    sha, bam = ung_vien.group(1), ma_bam_doan_ma(text)
    for duoi in LOAI_THEO_DUOI:
        if ma_bam_doan_ma(khuon_doan_ghep(sha, duoi)) == bam:
            return sha, duoi
    return None
