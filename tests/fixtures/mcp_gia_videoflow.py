"""Máy chủ MCP giả (stdio, JSON-RPC 2.0 mỗi dòng một tin) cho test all1_workflow.

Kịch bản đọc từ biến MCP_GIA_KICH_BAN: ok, chua_dang_nhap, headless, khong_du_an, capabilities_so, treo, loi.
Nếu có MCP_GIA_NHAT_KY thì ghi mỗi lời gọi tools/call thành một dòng JSON
{"ten", "doi_so", "cr"} (cr: dòng nhận được có chứa ký tự CR hay không).
Nếu có MCP_GIA_PID thì ghi PID của tiến trình vào tệp đó khi khởi động.
Đọc/ghi UTF-8 nhị phân, không phụ thuộc mã hoá của máy.
"""
import json
import os
import sys
import time

KICH_BAN = os.environ.get("MCP_GIA_KICH_BAN", "ok")
NHAT_KY = os.environ.get("MCP_GIA_NHAT_KY", "")
TEP_PID = os.environ.get("MCP_GIA_PID", "")
CR = bytes([13])


def _gui(msg: dict) -> None:
    sys.stdout.buffer.write(json.dumps(msg, ensure_ascii=False).encode("utf-8") + b"\n")
    sys.stdout.buffer.flush()


def _ket_qua(ten: str, doi_so: dict):
    if ten == "videoflow_version":
        kq = {"version": "gia", "mcp": {"mode": "headless" if KICH_BAN == "headless" else "window"},
              "capabilities": 5 if KICH_BAN == "capabilities_so" else ["project", "timeline", "flow"]}
        if KICH_BAN != "khong_du_an":
            kq["openProject"] = "C:/Gia/Dự án nền"
        return kq
    if ten == "flow_status":
        return {"loggedIn": KICH_BAN != "chua_dang_nhap", "running": False}
    if ten == "flow_get_plan":
        return {"scenes": []}
    return {"ok": True}


def main() -> None:
    if TEP_PID:
        with open(TEP_PID, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    for tho in sys.stdin.buffer:
        co_cr = CR in tho
        dong = tho.decode("utf-8").strip()
        if not dong:
            continue
        try:
            msg = json.loads(dong)
        except ValueError:
            continue
        phuong_thuc = msg.get("method")
        mid = msg.get("id")
        if mid is None:
            continue  # notifications/initialized và các thông báo khác
        if phuong_thuc == "initialize":
            _gui({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                "serverInfo": {"name": "gia"}}})
        elif phuong_thuc == "tools/call":
            p = msg.get("params") or {}
            ten, doi_so = p.get("name"), p.get("arguments") or {}
            if NHAT_KY:
                with open(NHAT_KY, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"ten": ten, "doi_so": doi_so, "cr": co_cr},
                                       ensure_ascii=False) + "\n")
            if KICH_BAN == "treo":
                time.sleep(60)
                return
            if KICH_BAN == "loi":
                _gui({"jsonrpc": "2.0", "id": mid, "result": {"isError": True, "content": [
                    {"type": "text", "text": "TTA VideoFlow is not open or not serving"}]}})
                continue
            _gui({"jsonrpc": "2.0", "id": mid, "result": {"content": [
                {"type": "text", "text": json.dumps(_ket_qua(ten, doi_so), ensure_ascii=False)}]}})
        else:
            _gui({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "khong ho tro"}})


if __name__ == "__main__":
    main()
