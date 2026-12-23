r"""Find the Claude Code process that started a hook, and tell whether it is still running (stdlib only).

The Trực ban `Stop` hook (`asyncRewake`) waits for hours. When its chat is archived or closed, Claude Code
exits but nothing ends the hook: it kept refreshing the "chờ lệnh" heartbeat (the web showed a closed chat
as on duty) and could claim a web instruction no chat would ever read. On Windows the hook runs as
`claude.exe → python (venv launcher) → python` (before 5.3.80 also through bash → bash → cmd), so the hook
walks up its ancestors once, remembers the first Claude Code process, and checks it on every poll.

A process is identified by pid **and** start time, so a recycled pid never passes for the old process.
Every lookup fails open: when the owner cannot be found, the hook behaves as before.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

CLAUDE_PROCESS_NAMES = frozenset({"claude", "claude.exe", "node", "node.exe"})
MAX_ANCESTOR_DEPTH = 12


@dataclass(frozen=True)
class ProcRef:
    pid: int
    name: str
    started: int | None


# --- Windows (ctypes + Toolhelp snapshot) -------------------------------------

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _TH32CS_SNAPPROCESS = 0x00000002
    _PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    _STILL_ACTIVE = 259
    _INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    class _PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    _k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    _k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    _k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]

    def _process_table() -> dict[int, tuple[int, str]]:
        snap = _k32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
        if not snap or snap == _INVALID_HANDLE_VALUE:
            return {}
        table: dict[int, tuple[int, str]] = {}
        try:
            entry = _PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            ok = _k32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                table[int(entry.th32ProcessID)] = (int(entry.th32ParentProcessID), entry.szExeFile)
                ok = _k32.Process32NextW(snap, ctypes.byref(entry))
        finally:
            _k32.CloseHandle(snap)
        return table

    def _start_time(pid: int) -> int | None:
        """Creation time (FILETIME ticks) of a running process, or None when it is not running."""
        handle = _k32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return None
        try:
            code = wintypes.DWORD()
            if not _k32.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != _STILL_ACTIVE:
                return None
            times = [wintypes.FILETIME() for _ in range(4)]
            if not _k32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
                return None
            return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            _k32.CloseHandle(handle)

    def _parent_and_name(pid: int, table: dict[int, tuple[int, str]]) -> tuple[int, str] | None:
        return table.get(pid)

else:

    def _process_table() -> dict[int, tuple[int, str]]:
        return {}

    def _read_stat(pid: int) -> list[str] | None:
        try:
            raw = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        # "pid (comm) state ppid ... starttime(22nd)" — comm may contain spaces and parentheses.
        close = raw.rfind(")")
        return [raw[raw.find("(") + 1 : close]] + raw[close + 2 :].split()

    def _start_time(pid: int) -> int | None:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return None
        except PermissionError:
            pass
        except OSError:
            return None
        stat = _read_stat(pid)
        if stat is None or len(stat) < 21:
            return 0  # alive, start time unknown (macOS): pid check only
        if stat[1] == "Z":
            return None  # zombie: exited, not yet reaped
        try:
            return int(stat[20])
        except ValueError:
            return 0

    def _parent_and_name(pid: int, table: dict[int, tuple[int, str]]) -> tuple[int, str] | None:
        stat = _read_stat(pid)
        if stat is not None and len(stat) > 2:
            try:
                return int(stat[2]), stat[0]
            except ValueError:
                return None
        if pid == os.getpid():
            return os.getppid(), Path(sys.executable).name
        return None


def ancestor_chain(start_pid: int | None = None, *, max_depth: int = MAX_ANCESTOR_DEPTH) -> list[ProcRef]:
    """The processes above `start_pid` (default: this one), nearest first."""
    table = _process_table()
    chain: list[ProcRef] = []
    pid = start_pid if start_pid is not None else os.getpid()
    seen = {pid}
    for _ in range(max_depth):
        info = _parent_and_name(pid, table)
        if info is None:
            break
        parent = info[0]
        if parent <= 0 or parent in seen:
            break
        parent_info = _parent_and_name(parent, table)
        name = parent_info[1] if parent_info else ""
        chain.append(ProcRef(pid=parent, name=name, started=_start_time(parent)))
        seen.add(parent)
        pid = parent
    return chain


def find_session_owner(names: frozenset[str] = CLAUDE_PROCESS_NAMES) -> ProcRef | None:
    """The nearest running Claude Code ancestor of this hook process, or None (fail open)."""
    try:
        for ref in ancestor_chain():
            if ref.name.lower() in names and ref.started is not None:
                return ref
    except Exception:  # noqa: BLE001 - never trap the session on a lookup error
        return None
    return None


def is_running(ref: ProcRef) -> bool:
    """True while the same process (pid + start time) is still running. Errors count as running."""
    try:
        started = _start_time(ref.pid)
    except Exception:  # noqa: BLE001
        return True
    if started is None:
        return False
    return not (ref.started and started and started != ref.started)
