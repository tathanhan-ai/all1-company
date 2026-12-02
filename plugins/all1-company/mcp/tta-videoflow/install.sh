#!/usr/bin/env bash
# Installs the TTA VideoFlow MCP server and its rules file on macOS and Linux,
# registers it with Claude Desktop and Claude Code, and writes source-read deny
# rules into ~/.claude/settings.json.
set -euo pipefail

INSTALL_DIR="$HOME/TTA-VideoFlow-MCP"
OVERWRITE_RULES=0
NO_DESKTOP=0
NO_CLAUDE_CODE=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --install-dir) INSTALL_DIR="$2"; shift 2 ;;
    --overwrite-rules) OVERWRITE_RULES=1; shift ;;
    --no-desktop) NO_DESKTOP=1; shift ;;
    --no-claude-code) NO_CLAUDE_CODE=1; shift ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

PACKAGE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUPS="$INSTALL_DIR/backups/$STAMP"
SERVER_NAME="tta-videoflow"
OS="$(uname -s)"
ARCH="$(uname -m)"

# Locate packaged binary (supports flat server/ or multi-arch bin/<os>-<arch>/)
BIN_SRC=""
if [ -f "$PACKAGE_DIR/server/tta-videoflow-mcp" ]; then
  BIN_SRC="$PACKAGE_DIR/server/tta-videoflow-mcp"
else
  case "$OS-$ARCH" in
    Darwin-arm64|Darwin-aarch64) SUB="macos-arm64" ;;
    Darwin-x86_64|Darwin-amd64)  SUB="macos-x64" ;;
    Linux-x86_64|Linux-amd64)    SUB="linux-x64" ;;
    Linux-aarch64|Linux-arm64)   SUB="linux-arm64" ;;
    *) echo "He dieu hanh/kien truc $OS-$ARCH chua duoc ho tro." >&2; exit 1 ;;
  esac
  if [ -f "$PACKAGE_DIR/bin/$SUB/tta-videoflow-mcp" ]; then
    BIN_SRC="$PACKAGE_DIR/bin/$SUB/tta-videoflow-mcp"
  fi
fi

if [ -z "$BIN_SRC" ] || [ ! -f "$BIN_SRC" ]; then
  echo "Khong tim thay binary tta-videoflow-mcp cho $OS/$ARCH trong '$PACKAGE_DIR'." >&2
  exit 1
fi

mkdir -p "$INSTALL_DIR"
INSTALL_DIR="$(cd "$INSTALL_DIR" && pwd)"
EXE="$INSTALL_DIR/tta-videoflow-mcp"

cp "$BIN_SRC" "$EXE"
chmod +x "$EXE"
for doc in LICENSE THIRD_PARTY_NOTICES.md; do
  if [ -f "$PACKAGE_DIR/server/$doc" ]; then
    cp "$PACKAGE_DIR/server/$doc" "$INSTALL_DIR/$doc"
  elif [ -f "$PACKAGE_DIR/$doc" ]; then
    cp "$PACKAGE_DIR/$doc" "$INSTALL_DIR/$doc"
  fi
done
echo "[OK] May chu MCP: $EXE"

# Rules file
RULES="$INSTALL_DIR/mcp-rules.md"
SHIPPED="$PACKAGE_DIR/mcp-rules.md"
if [ ! -f "$RULES" ]; then
  cp "$SHIPPED" "$RULES"
  echo "[OK] File rules moi: $RULES"
elif [ "$OVERWRITE_RULES" -eq 1 ]; then
  mkdir -p "$BACKUPS"
  cp "$RULES" "$BACKUPS/mcp-rules.md"
  cp "$SHIPPED" "$RULES"
  echo "[OK] Da thay file rules, ban cu o: $BACKUPS/mcp-rules.md"
else
  echo "[OK] Giu nguyen file rules cua ban: $RULES"
fi

merge_json_mcp() {
  local config="$1"
  python3 - "$config" "$SERVER_NAME" "$EXE" "$STAMP" <<'PY'
import json, pathlib, shutil, sys
cfg_path = pathlib.Path(sys.argv[1])
name, exe, stamp = sys.argv[2], sys.argv[3], sys.argv[4]
data = {}
if cfg_path.exists():
    raw = cfg_path.read_text(encoding="utf-8")
    if raw.strip():
        data = json.loads(raw)
    shutil.copy2(cfg_path, f"{cfg_path}.{stamp}.bak")
if not isinstance(data, dict):
    data = {}
servers = data.setdefault("mcpServers", {})
if not isinstance(servers, dict):
    servers = {}
    data["mcpServers"] = servers
servers[name] = {"command": exe, "args": ["auto"]}
cfg_path.parent.mkdir(parents=True, exist_ok=True)
cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
}

# Claude Desktop
if [ "$NO_DESKTOP" -eq 0 ]; then
  if [ "$OS" = "Darwin" ]; then
    DESKTOP_DIR="$HOME/Library/Application Support/Claude"
  else
    DESKTOP_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/Claude"
  fi
  if [ -d "$DESKTOP_DIR" ]; then
    merge_json_mcp "$DESKTOP_DIR/claude_desktop_config.json"
    echo "[OK] Claude Desktop: $DESKTOP_DIR/claude_desktop_config.json"
  else
    echo "[--] Khong thay Claude Desktop o '$DESKTOP_DIR'; xem HUONG-DAN.md de them tay."
  fi
fi

# Claude Code
if [ "$NO_CLAUDE_CODE" -eq 0 ]; then
  if command -v claude >/dev/null 2>&1; then
    claude mcp remove --scope user "$SERVER_NAME" >/dev/null 2>&1 || true
    if claude mcp add --scope user "$SERVER_NAME" "$EXE" auto >/dev/null 2>&1; then
      echo "[OK] Claude Code: da dang ky '$SERVER_NAME'"
    else
      echo "[WARN] Khong dang ky duoc qua claude CLI; thu: claude mcp add --scope user $SERVER_NAME \"$EXE\" auto" >&2
    fi
  elif [ -f "$HOME/.claude.json" ]; then
    merge_json_mcp "$HOME/.claude.json"
    echo "[OK] Claude Code: da cap nhat $HOME/.claude.json"
  else
    echo "[--] Khong thay Claude Code tren may; mo Claude Code mot lan roi cai lai."
  fi
fi

# Hard permission lock against reading app source/install files
SETTINGS="$HOME/.claude/settings.json"
python3 - "$SETTINGS" "$STAMP" <<'PY'
import json, pathlib, shutil, sys
path = pathlib.Path(sys.argv[1])
stamp = sys.argv[2]
deny_rules = [
    "Read(**/TTA-VideoFlow/app/**)",
    "Edit(**/TTA-VideoFlow/app/**)",
    "Grep(**/TTA-VideoFlow/app/**)",
    "Glob(**/TTA-VideoFlow/app/**)",
    "Read(**/TTA-VideoFlow/packaging/**)",
    "Edit(**/TTA-VideoFlow/packaging/**)",
    "Read(**/TTA VideoFlow.app/**)",
    "Edit(**/TTA VideoFlow.app/**)",
    "Read(**/com.tta.videoflow/**)",
    "Edit(**/com.tta.videoflow/**)",
    "Read(**/TTA-VideoFlow-MCP/tta-videoflow-mcp)",
    "Read(**/videoflow-mcp/tta-videoflow-mcp)",
    "Edit(**/TTA-VideoFlow-MCP/**)",
    "Edit(**/videoflow-mcp/**)",
]
data = {}
if path.exists():
    raw = path.read_text(encoding="utf-8")
    if raw.strip():
        data = json.loads(raw)
    shutil.copy2(path, f"{path}.{stamp}.bak")
if not isinstance(data, dict):
    data = {}
perms = data.setdefault("permissions", {})
if not isinstance(perms, dict):
    perms = {}
    data["permissions"] = perms
existing = list(perms.get("deny") or [])
for rule in deny_rules:
    if rule not in existing:
        existing.append(rule)
perms["deny"] = existing
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
echo "[OK] Da khoa cung quyen doc ma nguon/binary trong: $SETTINGS"

# Smoke test
HELLO='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"install","version":"1"}}}'
ANSWER="$(printf '%s\n' "$HELLO" | "$EXE" auto 2>/dev/null || true)"
case "$ANSWER" in
  *'"serverInfo"'*) echo "[OK] May chu MCP chay duoc." ;;
  *) echo "May chu MCP khong phan hoi: $EXE" >&2; exit 1 ;;
esac

echo ""
echo "Xong. Thoat han Claude roi mo lai."
