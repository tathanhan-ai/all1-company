"""Những chỗ Claude Desktop dừng lại chờ chủ, và cách đưa từng chỗ lên web (`ai_office.hooks.cho_chu`).

Bản đồ đầy đủ ở docs/25-ban-do-cho-chu.md. Module này chỉ có hàm thuần (không gọi mạng): `office_hook` dùng chúng.

* Lệnh chỉ đọc trong thư mục công ty (`Get-ChildItem`, `ls`, `cat`…): cho phép sẵn ở `PreToolUse`, vì công cụ `Read`
  của Claude vốn đã đọc được các tệp đó. Lệnh nào không chắc chỉ đọc thì để app hỏi (và câu hỏi lên web).
* Biểu mẫu của máy chủ MCP (`Elicitation`, dạng form): mỗi ô thành một câu hỏi trên web.
"""

from __future__ import annotations

import os
import re
import shlex
from pathlib import Path
from typing import Any

from ai_office.text_vn import nfc

# --- Đường dẫn được bảo vệ -----------------------------------------------------------------------------------
# Claude Code coi các thư mục, tệp dưới đây là "protected paths" (https://code.claude.com/docs/en/permission-modes,
# mục Protected paths): ở chế độ thường, mọi lần ghi phải bấm trong hộp hỏi của chính app; quy tắc cho phép và lời
# "allow" của hook không thay được. all1 (2026-12-08): CEO sửa `.claude/agents/san-xuat.md`, chủ bấm "Cho phép một
# lần" trên web 4 lần, hook trả allow cả 4, app vẫn báo "you haven't granted it yet" và không hiện hộp hỏi.
# Hook để những lần ghi này cho hộp hỏi của app (web hiện dải đỏ "đang chờ ở máy" qua hook Notification).

PROTECTED_DIRS = frozenset(
    {".git", ".vscode", ".idea", ".husky", ".cargo", ".devcontainer", ".yarn", ".mvn", ".claude"}
)
PROTECTED_FILES = frozenset(
    {
        ".gitconfig", ".gitmodules", ".bashrc", ".bash_profile", ".bash_login", ".bash_aliases", ".bash_logout",
        ".zshrc", ".zprofile", ".zshenv", ".zlogin", ".zlogout", ".profile", ".envrc", ".npmrc", ".yarnrc",
        ".yarnrc.yml", ".pnp.cjs", ".pnp.loader.mjs", ".pnpmfile.cjs", "bunfig.toml", ".bunfig.toml", ".bazelrc",
        ".bazelversion", ".bazeliskrc", ".pre-commit-config.yaml", "lefthook.yml", "lefthook.yaml", ".lefthook.yml",
        ".lefthook.yaml", "gradle-wrapper.properties", "maven-wrapper.properties", ".devcontainer.json",
        ".ripgreprc", "pyrightconfig.json", ".mcp.json", ".claude.json", "remote-settings.json",
    }
)
# Inside `.claude/`: Claude's own worktrees, plan files and the agents' memory notes are not protected.
_CLAUDE_EXCEPTIONS = ("worktrees", "agent-memory", "plans")
_WRITE_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit"})


def protected_write_path(tool_name: str, tool_input: dict[str, Any]) -> str | None:
    """The protected path a file tool is about to write, or None. Only the app's own dialog can allow it."""
    if tool_name not in _WRITE_TOOLS:
        return None
    raw = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "").strip()
    if not raw:
        return None
    parts = [p.lower() for p in re.split(r"[\\/]+", raw) if p]
    if not parts:
        return None
    if parts[-1] in PROTECTED_FILES:
        return raw
    for i, part in enumerate(parts[:-1]):
        if part == ".config" and i + 1 < len(parts) - 1 and parts[i + 1] == "git":
            return raw
        if part in PROTECTED_DIRS:
            rest = parts[i + 1 : -1]
            if part == ".claude" and rest and (
                rest[0] in _CLAUDE_EXCEPTIONS
                or (rest[0] == "projects" and "memory" in rest[1:])  # auto memory notes
                or (rest[0] == "jobs" and "tmp" in rest[1:])  # a background session's scratch
            ):
                return None
            return raw
    return None


# --- Lệnh chỉ đọc --------------------------------------------------------------------------------------------

READONLY_POWERSHELL = frozenset(
    {
        "get-childitem", "gci", "ls", "dir", "get-content", "gc", "cat", "type", "get-item", "gi", "test-path",
        "select-string", "sls", "measure-object", "measure", "get-location", "pwd", "gl", "resolve-path", "rvpa",
        "get-filehash", "get-itemproperty", "gp", "select-object", "select", "sort-object", "sort", "format-table",
        "ft", "format-list", "fl", "format-wide", "fw", "out-string", "split-path", "join-path", "get-unique",
        "convertfrom-json", "get-date",
    }
)
READONLY_POSIX = frozenset(
    {"ls", "cat", "head", "tail", "wc", "grep", "rg", "pwd", "stat", "file", "du", "tree", "sort", "uniq", "jq", "date",
     "find", "dir", "type"}
)
# Anything that chains, redirects, substitutes or reaches outside the file system is never "read only" here.
_FORBIDDEN = re.compile(r"[;&><`{}\n\r]|\$|@\(|\|\|")
_FIND_WRITES = re.compile(r"(?i)-(exec|execdir|ok|okdir|delete|fprint|fprint0|fprintf|fls)\b")
_PROVIDER = re.compile(r"(?i)^[a-z]{2,}:")  # env:, hklm:, cert:, variable:… (a drive letter is one letter)


def _tokens(segment: str) -> list[str] | None:
    try:
        parts = shlex.split(segment, posix=False)
    except ValueError:
        return None
    return [p[1:-1] if len(p) >= 2 and p[0] == p[-1] and p[0] in "'\"" else p for p in parts]


def _looks_like_path(token: str) -> bool:
    return bool(re.match(r"^[A-Za-z]:[\\/]", token)) or token.startswith((".", "~", "/", "\\")) or "\\" in token or "/" in token


def _inside(token: str, root: Path, cwd: Path) -> bool:
    raw = os.path.expanduser(token.replace("*", "x").replace("?", "x"))
    try:
        target = (Path(raw) if Path(raw).is_absolute() else cwd / raw).resolve()
        root_r = root.resolve()
    except (OSError, ValueError):
        return False
    return target == root_r or root_r in target.parents


_PIXEL_LOG = re.compile(r"(?:^|/)pixel-[^/]*\.log")
_WILDCARD = re.compile(r"[*?\[]")


def _touches_pixel_log(tok: str) -> bool:
    """A token naming a pixel server log (or a wildcard inside nhat-ky/runtime that would match one): once held the web token."""
    low = tok.replace("\\", "/").lower()
    return bool(_PIXEL_LOG.search(low)) or ("nhat-ky/runtime" in low and bool(_WILDCARD.search(low)))


# Commands that print file CONTENT (a log can hold secrets): kept to a named file, never a folder, a search tree or a pipe.
_CONTENT_READERS = frozenset(
    {"cat", "head", "tail", "type", "more", "get-content", "gc", "grep", "rg", "select-string", "sls", "findstr", "sort",
     "uniq", "jq"}
)
_SHORT_FLAG_READERS = frozenset({"grep", "rg", "head", "tail", "sort", "uniq", "jq"})
_RECURSE_LONG = frozenset({"-recurse", "-recursive", "--recursive", "-rec", "-recur", "/s"})


def _is_recursive_flag(name: str, tok: str) -> bool:
    low = tok.lower()
    if low in _RECURSE_LONG or (low.startswith("-rec") and len(low) > 3 and "recurse".startswith(low[1:])):
        return True
    return name in _SHORT_FLAG_READERS and bool(re.fullmatch(r"-[a-z0-9]+", low)) and "r" in low


def _references_nhat_ky(tok: str) -> bool:
    return "nhat-ky" in tok.replace("\\", "/").lower().split("/")


_GLOBBY = re.compile(r"[*?\[\]~]")


def _bare(tok: str) -> str:
    return tok.replace('"', "").replace("'", "")


def _under(path: Path, base: Path) -> bool:
    p, q = os.path.normcase(str(path)), os.path.normcase(str(base))
    return p == q or p.startswith(q.rstrip("\\/") + os.sep)


def _hidden_dot_component(raw: str) -> bool:
    """A path component ending in '.' (Windows drops it, so `nhat-ky.` is nhat-ky) other than '.' and '..'."""
    return any(c.endswith(".") and c not in (".", "..") for c in re.split(r"[\/]", raw) if c)


def _reader_reads_too_much(name: str, toks: list[str], root: Path, here: Path, after_pipe: bool) -> bool:
    """Content readers are auto-allowed only on plain, named FILES of the company outside nhat-ky/ and .memory/:
    never behind a pipe, recursive, aimed at a folder, a wildcard, a short name or a disguised spelling."""
    if after_pipe:
        return True
    args = [t for t in toks[1:] if t]
    if any(_is_recursive_flag(name, t) for t in args if t.startswith(("-", "/"))):
        return True
    root_r = root.resolve()
    forbidden = (root_r / "nhat-ky", root_r / ".memory")
    try:
        here_r = here.resolve()
    except (OSError, ValueError):
        return True
    if any(_under(here_r, f) for f in forbidden):
        return True
    candidates: list[str] = []
    for tok in args:
        clean = _bare(tok)
        if "," in clean or _GLOBBY.search(clean) or _references_nhat_ky(clean):
            return True  # a comma is a list separator in PowerShell: never split, never auto-allow
        if tok.startswith("-"):
            cut = [i for i in (clean.find(":"), clean.find("=")) if i >= 0]
            value = clean[min(cut) + 1 :] if cut else ""
            if not cut and re.search(r"[\\/]", clean):
                return True  # `-fPATH`: the rest of a short flag is its value (grep -f reads it as a file name)
        elif name == "findstr" and tok.startswith("/"):
            if ":" not in clean and "=" not in clean and re.search(r"[\\/]", clean[1:]):
                return True
            continue
        else:
            value = clean
        if value:
            if _hidden_dot_component(value) or _references_nhat_ky(value):
                return True
            candidates.append(value)
    for value in candidates:
        target = Path(value) if Path(value).is_absolute() else here / value
        try:
            if not os.path.lexists(target):
                continue
            if _looks_like_path(value) and not _inside(value, root, here):
                return True
            resolved = target.resolve()
            if not resolved.is_file() or not _under(resolved, root_r) or any(_under(resolved, f) for f in forbidden):
                return True
        except (OSError, ValueError):
            return True
    if name == "rg":
        plain = [t for t in args if not t.startswith("-")]
        return not any(_looks_like_path(t) for t in plain[1:])
    return False


def readonly_shell_command(command: str, project_root: Path, cwd: str | None = None) -> bool:
    """True only for a command that surely just reads inside the company folder."""
    text = nfc(str(command or "")).strip()
    if not text or len(text) > 600 or _FORBIDDEN.search(text):
        return False
    root = Path(project_root)
    here = Path(cwd) if cwd else root
    for index, segment in enumerate(text.split("|")):
        toks = _tokens(segment.strip())
        if not toks:
            return False
        name = toks[0].lower()
        if name.endswith(".exe"):
            name = name[:-4]
        if name not in READONLY_POWERSHELL and name not in READONLY_POSIX:
            return False
        if name == "find" and _FIND_WRITES.search(segment):
            return False
        if name in _CONTENT_READERS and _reader_reads_too_much(name, toks, root, here, index > 0):
            return False
        for tok in toks[1:]:
            if not tok or tok.startswith("-"):
                continue
            if _PROVIDER.match(tok):
                return False
            if _touches_pixel_log(tok):
                return False
            if _looks_like_path(tok) and not _inside(tok, root, here):
                return False
    return _inside(str(here), root, root)


# --- Biểu mẫu của máy chủ MCP (Elicitation, dạng form) -------------------------------------------------------

FORM_HEADER = "Biểu mẫu"
FORM_SEND = "Gửi thông tin"
FORM_DECLINE = "Từ chối"
FORM_TYPE_IN = "Điền ở ô ghi chú"
FORM_EMPTY = "Bỏ trống"
FORM_YES, FORM_NO = "Có", "Không"
MAX_FORM_FIELDS = 3  # a web question batch holds 4 questions: the decision plus 3 fields


def _field_choices(spec: dict[str, Any]) -> list[tuple[str, Any]] | None:
    """(label, value) choices for one form field, or None when it cannot be answered on the web."""
    kind = str(spec.get("type") or "")
    enum = spec.get("enum")
    if isinstance(enum, list) and 2 <= len(enum) <= 4 and all(isinstance(v, (str, int, float)) for v in enum):
        names = spec.get("enumNames") if isinstance(spec.get("enumNames"), list) else None
        labels = [str(names[i]) if names and i < len(names) else str(v) for i, v in enumerate(enum)]
        return list(zip(labels, enum))
    if kind == "boolean":
        return [(FORM_YES, True), (FORM_NO, False)]
    if kind in ("string", "number", "integer") and not enum:
        return [(FORM_TYPE_IN, None), (FORM_EMPTY, None)]
    return None


def form_questions(server: str, message: str, schema: dict[str, Any]) -> list[dict[str, Any]] | None:
    """Web questions for a form-mode elicitation, or None when the form is too large or too complex."""
    props = schema.get("properties") if isinstance(schema, dict) else None
    if not isinstance(props, dict) or not props or len(props) > MAX_FORM_FIELDS:
        return None
    questions = [
        {
            "question": nfc(f"Máy chủ {server} xin thông tin: {' '.join(str(message or '').split())}"),
            "header": FORM_HEADER,
            "options": [{"label": FORM_SEND, "description": "Gửi các ô dưới đây"}, {"label": FORM_DECLINE}],
            "multiSelect": False,
        }
    ]
    required = set(schema.get("required") or [])
    for name, spec in props.items():
        if not isinstance(spec, dict):
            return None
        choices = _field_choices(spec)
        if choices is None:
            return None
        title = str(spec.get("title") or name)
        hint = " ".join(str(spec.get("description") or "").split())
        questions.append(
            {
                "question": nfc(f"{title}{' (bắt buộc)' if name in required else ''}{': ' + hint if hint else ''}"),
                "header": str(name)[:24],
                "options": [{"label": label} for label, _ in choices],
                "multiSelect": False,
            }
        )
    return questions


def _note(answer: str) -> str:
    return answer.split("Ghi chú:", 1)[1].strip() if "Ghi chú:" in answer else ""


def form_content(
    schema: dict[str, Any], questions: list[dict[str, Any]], answers: dict[str, str]
) -> dict[str, Any] | None:
    """The hook output (`action` + `content`) for the owner's web answers, or None to leave it to the dialog."""
    head = nfc(str(answers.get(questions[0]["question"]) or "")).strip()
    if head.startswith(FORM_DECLINE):
        return {"action": "decline"}
    if not head.startswith(FORM_SEND):
        return None
    props = schema.get("properties") or {}
    required = set(schema.get("required") or [])
    content: dict[str, Any] = {}
    for (name, spec), q in zip(props.items(), questions[1:]):
        answer = nfc(str(answers.get(q["question"]) or "")).strip()
        choices = _field_choices(spec) or []
        picked = next((value for label, value in choices if answer.startswith(label) and value is not None), None)
        if picked is not None:
            content[name] = picked
            continue
        typed = _note(answer) or ("" if answer.startswith((FORM_TYPE_IN, FORM_EMPTY)) else answer)
        if not typed:
            if name in required:
                return None  # a required field left empty: the dialog asks again
            continue
        kind = str(spec.get("type") or "string")
        try:
            content[name] = int(typed) if kind == "integer" else float(typed) if kind == "number" else typed
        except ValueError:
            return None
    return {"action": "accept", "content": content}


# --- Thông báo "đang chờ chủ ở máy" (Notification) -----------------------------------------------------------

# Notification types meaning: something waits for the owner inside Claude Desktop right now.
WAITING_NOTIFICATIONS = frozenset(
    {"permission_prompt", "elicitation_dialog", "elicitation_url_dialog", "agent_needs_input"}
)
NOTIFICATION_MATCHER = "|".join(sorted(WAITING_NOTIFICATIONS))


# --- Công cụ Chrome (Claude in Chrome): đọc, bấm hay ghi ---------------------------------------------------
CHROME_PREFIX = "mcp__claude-in-chrome__"
# Danh sách cho phép: chỉ những gì biết chắc là chỉ đọc mới là "doc"; mọi thứ lạ đều là "ghi".
_CHROME_DOC_CONG_CU = frozenset(
    {
        "read_page", "get_page_text", "find", "tabs_context", "tabs_context_mcp", "tabs_create", "tabs_create_mcp",
        "tabs_close", "tabs_close_mcp", "navigate", "read_console_messages", "read_network_requests",
        "list_connected_browsers", "resize_window",
    }
)
_CHROME_BAM_CONG_CU = frozenset({"select_browser", "switch_browser"})
_CHROME_DOC_HANH_DONG = frozenset({"screenshot", "zoom", "scroll", "scroll_to", "hover", "wait"})
_CHROME_THU_TU = {"doc": 0, "bam": 1, "ghi": 2}


def chrome_name(tool_name: Any) -> str:
    name = str(tool_name or "").strip().lower()
    return name[len(CHROME_PREFIX):] if name.startswith(CHROME_PREFIX) else name


def chrome_action(tool_name: str, tool_input: dict[str, Any]) -> str:
    """"doc" | "bam" | "ghi" cho một lần gọi công cụ Chrome (tên có hoặc không có tiền tố `mcp__claude-in-chrome__`).

    Danh sách cho phép, không phân biệt hoa thường: công cụ hay hành động lạ, sai kiểu (kể cả `gif_creator`, `right_click`)
    đều là "ghi". `browser_batch` lấy mức mạnh nhất của các bước bên trong.
    """
    name = chrome_name(tool_name)
    inp = tool_input if isinstance(tool_input, dict) else {}
    if name in _CHROME_DOC_CONG_CU:
        return "doc"
    if name in _CHROME_BAM_CONG_CU:
        return "bam"
    if name == "computer":
        action = inp.get("action")
        if not isinstance(action, str):
            return "ghi"
        action = action.strip().lower()
        if action in _CHROME_DOC_HANH_DONG:
            return "doc"
        return "bam" if action == "left_click" else "ghi"
    if name == "browser_batch":
        steps = inp.get("actions")
        if not isinstance(steps, list):
            return "ghi"
        worst = "doc"
        for step in steps:
            if not isinstance(step, dict):
                return "ghi"
            sub = step.get("input") if isinstance(step.get("input"), dict) else {}
            kind = chrome_action(str(step.get("name") or ""), sub)
            if _CHROME_THU_TU[kind] > _CHROME_THU_TU[worst]:
                worst = kind
        return worst
    return "ghi"
