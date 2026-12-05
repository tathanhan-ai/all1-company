"""Keep the human-written tables of `ops/bots.md` in step with the roster (VPS-05).

`OfficeOperationsEngine._sync_bots_markdown()` used to rewrite only the generated block at the end of
`ops/bots.md`. Turning a module role on from the Web UI (:3100) then left the "## Phòng ban" and
"## Vai module" tables saying `TẮT`, so staff reading the file saw two tables that disagree and stopped.

`sync_bots_tables(text, roster)` updates, in place and without touching any other line:

- "## Vai lõi" / "## Vai module": the "Trạng thái" cell of every row whose "Tên agent" is a roster slug
  (`BẬT` when active; `DỰ KIẾN` is kept for an inactive role, anything else becomes `TẮT`).
- "## Phòng ban": inactive roles leave "Thành viên đang bật"; a newly active role is placed in the row
  that already lists it, else the row of its roster department, else a new row when it is a department
  head (members of that department parked in `leader`'s row move with it), else `leader`'s row.
- "## Nấc quyền theo loại việc": one level-1 row per default skill of each active role that has none.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

from .text_vn import nfc

_SLUG_CELL_RE = re.compile(r"`([a-z0-9][a-z0-9_-]*)`")


def _dept_key(name: str) -> str:
    clean = nfc(str(name)).lower().replace("&", " và ")
    clean = re.sub(r"\(.*?\)", " ", clean)
    clean = re.sub(r"^phòng\s+", "", clean.strip())
    return re.sub(r"\s+", " ", clean).strip()


def _split_row(line: str) -> list[str] | None:
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")) or len(s) < 2:
        return None
    return [c.strip() for c in s[1:-1].split("|")]


def _join_row(cells: Iterable[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _is_separator(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells if c) and any(cells)


class _Table:
    """A markdown table located under a `## <heading>` section (first table in that section)."""

    def __init__(self, lines: list[str], heading: str) -> None:
        self.lines = lines
        self.header: list[str] = []
        self.rows: list[int] = []  # indices into `lines` of data rows
        self.end = -1  # index of the line after the last table line
        start = next((i for i, ln in enumerate(lines) if ln.strip() == f"## {heading}"), -1)
        if start == -1:
            return
        i = start + 1
        while i < len(lines) and not lines[i].startswith("## "):
            cells = _split_row(lines[i])
            nxt = _split_row(lines[i + 1]) if i + 1 < len(lines) else None
            if cells is not None and nxt is not None and _is_separator(nxt):
                self.header = cells
                j = i + 2
                while j < len(lines) and _split_row(lines[j]) is not None:
                    self.rows.append(j)
                    j += 1
                self.end = j
                return
            i += 1

    @property
    def ok(self) -> bool:
        return bool(self.header)

    def col(self, name: str) -> int:
        try:
            return self.header.index(name)
        except ValueError:
            return -1

    def cells(self, idx: int) -> list[str]:
        cells = _split_row(self.lines[idx]) or []
        return cells + [""] * (len(self.header) - len(cells))

    def set_cells(self, idx: int, cells: list[str]) -> None:
        self.lines[idx] = _join_row(cells)


def _slugs_in(cell: str) -> list[str]:
    return _SLUG_CELL_RE.findall(cell)


def _fmt_slugs(slugs: list[str]) -> str:
    return ", ".join(f"`{s}`" for s in slugs)


def _sync_status_table(lines: list[str], heading: str, by_slug: dict[str, dict[str, Any]]) -> None:
    t = _Table(lines, heading)
    c_agent, c_state = t.col("Tên agent"), t.col("Trạng thái")
    if not t.ok or c_agent < 0 or c_state < 0:
        return
    for idx in t.rows:
        cells = t.cells(idx)
        slugs = _slugs_in(cells[c_agent])
        role = by_slug.get(slugs[0]) if slugs else None
        if role is None:
            continue
        current = cells[c_state].strip().strip("*").upper()
        if role["active"]:
            new = "BẬT"
        elif current == "DỰ KIẾN":
            new = "DỰ KIẾN"
        else:
            new = "TẮT"
        if cells[c_state] != new:
            cells[c_state] = new
            t.set_cells(idx, cells)


def _sync_departments(lines: list[str], roster: list[dict[str, Any]]) -> None:
    t = _Table(lines, "Phòng ban")
    c_name, c_chat, c_head = t.col("Phòng"), t.col("Đoạn chat của phòng"), t.col("Trưởng phòng")
    c_mem, c_rev = t.col("Thành viên đang bật"), t.col("Người chấm trưởng phòng")
    if not t.ok or min(c_name, c_head, c_mem) < 0:
        return
    active = {r["slug"]: r for r in roster if r["active"]}
    by_slug = {r["slug"]: r for r in roster}

    # Current placement read from the table.
    rows: list[dict[str, Any]] = []
    for idx in t.rows:
        cells = t.cells(idx)
        heads = _slugs_in(cells[c_head])
        rows.append(
            {
                "idx": idx,
                "cells": cells,
                "key": _dept_key(cells[c_name]),
                "head": heads[0] if heads else None,
                "members": _slugs_in(cells[c_mem]),
                "orig": _slugs_in(cells[c_mem]),
            }
        )

    def placed(slug: str) -> bool:
        return any(r["head"] == slug or slug in r["members"] for r in rows)

    # 1. Drop roles that are no longer active from member lists.
    for r in rows:
        r["members"] = [m for m in r["members"] if m in active or m not in by_slug]

    leader_row = next((r for r in rows if r["head"] == "leader"), None)
    new_rows: list[dict[str, Any]] = []

    # 2. Newly active department heads with no row of their own get a new department row.
    for slug, role in active.items():
        if slug == "ceo" or placed(slug) or not role.get("is_department_head"):
            continue
        dept_name = nfc(str(role["department_name"])).replace(" & ", " và ").replace("&", "và").strip()
        key = _dept_key(dept_name)
        if any(r["key"] == key for r in rows + new_rows):
            continue
        cells = [""] * len(t.header)
        cells[c_name] = dept_name
        if c_chat >= 0:
            cells[c_chat] = f"Phòng {dept_name}"
        cells[c_head] = f"`{slug}`"
        if c_rev >= 0:
            cells[c_rev] = f"`{role.get('reviewer_slug') or 'ceo'}`"
        c_area = t.col("Mảng việc")
        if c_area >= 0:
            cells[c_area] = "chưa có dữ liệu"
        row = {"idx": None, "cells": cells, "key": key, "head": slug, "members": [], "orig": None}
        # Members of this department parked temporarily in leader's row move to their own department.
        if leader_row is not None:
            moving = [
                m for m in leader_row["members"]
                if m in active and _dept_key(active[m]["department_name"]) == key
            ]
            leader_row["members"] = [m for m in leader_row["members"] if m not in moving]
            row["members"].extend(moving)
        new_rows.append(row)
        rows.append(row)

    # 3. Remaining newly active members: their department's row, else leader's row.
    for slug, role in active.items():
        if slug == "ceo" or placed(slug):
            continue
        key = _dept_key(role["department_name"])
        target = next((r for r in rows if r["key"] == key), None) or leader_row
        if target is not None:
            target["members"].append(slug)

    for r in rows:
        if r["idx"] is not None and r["members"] == r["orig"]:
            continue
        r["cells"][c_mem] = _fmt_slugs(r["members"])
        if r["idx"] is not None:
            t.set_cells(r["idx"], r["cells"])
    if new_rows:
        insert_at = t.end if t.end != -1 else len(lines)
        lines[insert_at:insert_at] = [_join_row(r["cells"]) for r in new_rows]


def _sync_trust_levels(lines: list[str], roster: list[dict[str, Any]]) -> None:
    t = _Table(lines, "Nấc quyền theo loại việc")
    c_role, c_kind = t.col("Vai"), t.col("Loại việc")
    if not t.ok or c_role < 0 or c_kind < 0:
        return
    have: set[tuple[str, str]] = set()
    for idx in t.rows:
        cells = t.cells(idx)
        roles, kinds = _slugs_in(cells[c_role]), _slugs_in(cells[c_kind])
        if roles and kinds:
            have.add((roles[0], kinds[0]))
    additions: list[str] = []
    for role in roster:
        if not role["active"] or role["slug"] == "ceo":
            continue
        for skill in role.get("default_skills") or []:
            if (role["slug"], skill) in have:
                continue
            have.add((role["slug"], skill))
            cells = [""] * len(t.header)
            cells[c_role] = f"`{role['slug']}`"
            cells[c_kind] = f"`{skill}`"
            for name, value in (("Nấc", "1"), ("Số lần liền đạt từ 8", "0")):
                if t.col(name) >= 0:
                    cells[t.col(name)] = value
            additions.append(_join_row(cells))
    if additions:
        lines[t.end : t.end] = additions


def sync_bots_tables(text: str, roster: list[dict[str, Any]]) -> str:
    """Return `text` (a full `ops/bots.md`) with its human tables matched to `roster`."""
    lines = text.split("\n")
    by_slug = {r["slug"]: r for r in roster}
    _sync_status_table(lines, "Vai lõi", by_slug)
    _sync_status_table(lines, "Vai module", by_slug)
    _sync_departments(lines, roster)
    _sync_trust_levels(lines, roster)
    return "\n".join(lines)
