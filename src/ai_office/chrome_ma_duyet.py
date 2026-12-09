"""Hai đoạn mã `javascript_tool` đã duyệt cho trình soạn Business Suite, và mã băm để hook nhận ra chúng.

Hook Chrome (`office_hook.handle_chrome_tool`) chỉ cho vai Đăng bài chạy đúng hai đoạn dưới đây, so bằng mã băm của
văn bản đã chuẩn hoá (`ma_bam_doan_ma`). Đoạn chặn lấy từ thử thật 08/12/2026 (research_notes: thu_that_08-12-2026.md),
thêm bước gỡ nhãn các ô cũ để `find "vpai-file-input"` chỉ trả về ô mới nhất.
"""

from __future__ import annotations

import hashlib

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


def ma_bam_doan_ma(text: str) -> str:
    """sha256 (hex) của đoạn mã đã chuẩn hoá: CRLF và CR thành LF, bỏ khoảng trắng cuối mỗi dòng, bỏ khoảng trắng hai đầu."""
    chuan = text.replace("\r\n", "\n").replace("\r", "\n")
    chuan = "\n".join(dong.rstrip() for dong in chuan.split("\n")).strip()
    return hashlib.sha256(chuan.encode("utf-8")).hexdigest()


MA_DA_DUYET: frozenset[str] = frozenset({ma_bam_doan_ma(DOAN_CHAN), ma_bam_doan_ma(DOAN_DOC)})
