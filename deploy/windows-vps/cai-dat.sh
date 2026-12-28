#!/usr/bin/env bash
# Cài đặt phần mềm portable cho VanPhongAI v5.0 trên macOS và Linux, không cần sudo.
# Mọi công cụ tải về đặt trong AI_OFFICE_HOME (mặc định ~/.ai-office):
#   tools/node   Node.js LTS từ nodejs.org (kiểm SHASUMS256.txt)
#   tools/uv     uv từ github.com/astral-sh/uv (kiểm SHA256 của GitHub)
#   tools/gh     GitHub CLI từ github.com/cli/cli (kiểm SHA256 của GitHub)
#   tools/ffmpeg Linux: FFmpeg GPL từ github.com/BtbN/FFmpeg-Builds; macOS: Homebrew
#   python, venv Python 3.12 do uv cài (cài VanPhongAI [neural,web,creative] + autovideo)
#
# Dùng:
#   bash cai-dat.sh kiem                chỉ kiểm tra (100% chỉ đọc, mã thoát 0)
#   bash cai-dat.sh 0|1|2|3|4           cài theo mức
#   bash cai-dat.sh phan node ffmpeg python python-day-du vanphong-core pixel-office git zerotts giong-doc video-co-ban
#   (mức 1 cài kèm ffmpeg + giong-doc để dựng video; đặt AI_OFFICE_KHONG_VIDEO=1 để bỏ, docs/26)
#   bash cai-dat.sh dang-ky-plugin      đăng ký Plugin nội bộ vanphong-ai (.claude-plugin/)
#   bash cai-dat.sh go                  gỡ công cụ portable đã cài (giữ nguyên workspaces.json & secrets/)
# Biến môi trường: AI_OFFICE_HOME, AI_OFFICE_DANG_KY_PLUGIN=1, ALL1_KHONG_SUA_PATH=1, ALL1_TAI_MOI=1.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENGINE_ROOT="${ENGINE_ROOT:-$(cd "$SCRIPT_DIR/../.." && pwd)}"
AI_OFFICE_HOME="${AI_OFFICE_HOME:-${ALL1_HOME:-$HOME/.ai-office}}"
TOOLS="$AI_OFFICE_HOME/tools"
VENV="$AI_OFFICE_HOME/venv"
VENV_PY="$VENV/bin/python"
ENGINE_VENV_PY="$ENGINE_ROOT/.venv/bin/python"
TAI="$AI_OFFICE_HOME/tai-ve"
OS="$(uname -s)"
ARCH="$(uname -m)"
# edge-tts không phải API chính thức, Microsoft đổi cơ chế theo đợt (lỗi 403): ghim bản đã thử (docs/26).
PHIEN_BAN_EDGE_TTS="7.4.2"
GOI_GIONG_DOC=("edge-tts==$PHIEN_BAN_EDGE_TTS")
GOI_PY=(numpy "opencv-python-headless==4.10.0.84" faster-whisper "${GOI_GIONG_DOC[@]}")
# resemblyzer cài riêng với --no-deps: webrtcvad cần trình biên dịch C; webrtcvad-wheels là bản dựng sẵn.
GOI_PY_DAY_DU=(pillow scipy playwright rembg yt-dlp librosa webrtcvad-wheels)
LOI=0

buoc() { printf '==> %s\n' "$*"; }
ghi() { printf '    %s\n' "$*"; }
co_lenh() { command -v "$1" >/dev/null 2>&1; }

case "$OS" in
  Darwin) HE=mac ;;
  Linux) HE=linux ;;
  *) echo "Hệ điều hành $OS: trên Windows dùng deploy/windows-vps/cai-dat.ps1"; exit 2 ;;
esac
case "$ARCH" in
  arm64|aarch64) KT=arm64 ;;
  x86_64|amd64) KT=x64 ;;
  *) echo "Kiến trúc $ARCH chưa hỗ trợ"; exit 2 ;;
esac

sha256() {
  if co_lenh sha256sum; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

tai_da_kiem() { # url sha đích
  local lan
  for lan in 1 2; do
    if curl -fsSL "$1" -o "$3" && [ "$(sha256 "$3")" = "$2" ]; then return 0; fi
    rm -f "$3"
    ghi "Lần tải $lan lỗi hoặc mã SHA256 không khớp: $1"
  done
  return 1
}

tai_san_github() { # repo mẫu-regex -> in "tên url sha"
  local json
  json="$(curl -fsSL -H 'User-Agent: vanphongai-cai-dat' "https://api.github.com/repos/$1/releases/latest")"
  printf '%s\n' "$json" | tr ',' '\n' | awk -v m="$2" '
    /"name":/ { n=$0; sub(/.*"name": *"/, "", n); sub(/".*/, "", n); cur=n; d="" }
    /"digest":/ { d=$0; sub(/.*"sha256:/, "", d); sub(/".*/, "", d); if (length(d) != 64) d="" }
    /"browser_download_url":/ { u=$0; sub(/.*"browser_download_url": *"/, "", u); sub(/".*/, "", u); if (cur ~ m && d != "") print cur, u, d }' | sort -V | tail -n1
}

them_path() { # thư mục
  case ":$PATH:" in *":$1:"*) ;; *) PATH="$1:$PATH" ;; esac
  [ "${ALL1_KHONG_SUA_PATH:-0}" = 1 ] && return 0
  local f dong="export PATH=\"$1:\$PATH\" # ai-office-cai-dat"
  for f in "$HOME/.zshrc" "$HOME/.bashrc"; do
    [ -f "$f" ] || [ "$f" = "$HOME/.zshrc" -a "$HE" = mac ] || continue
    grep -qF "$dong" "$f" 2>/dev/null || printf '%s\n' "$dong" >> "$f"
  done
}

dat_bien() { # tên giá-trị
  export "$1=$2"
  [ "${ALL1_KHONG_SUA_PATH:-0}" = 1 ] && return 0
  local f dong="export $1=\"$2\" # ai-office-cai-dat"
  for f in "$HOME/.zshrc" "$HOME/.bashrc"; do
    [ -f "$f" ] || [ "$f" = "$HOME/.zshrc" -a "$HE" = mac ] || continue
    if [ -f "$f" ]; then
      sed -i.bak "/^export $1=.*# ai-office-cai-dat$/d" "$f" 2>/dev/null && rm -f "$f.bak"
    fi
    printf '%s\n' "$dong" >> "$f"
  done
}

nap_path_all1() {
  local d
  for d in "$TOOLS/node/bin" "$TOOLS/ffmpeg/bin" "$TOOLS/gh/bin" "$VENV/bin"; do
    if [ -d "$d" ]; then
      case ":$PATH:" in *":$d:"*) ;; *) PATH="$d:$PATH" ;; esac
    fi
  done
  export PATH
}

python_chon() {
  if [ "${ALL1_TAI_MOI:-0}" != 1 ]; then
    if [ -x "$ENGINE_VENV_PY" ]; then echo "$ENGINE_VENV_PY"; return 0; fi
    if [ -x "$VENV_PY" ]; then echo "$VENV_PY"; return 0; fi
    if [ -n "${AI_OFFICE_PYTHON:-}" ] && [ -x "$AI_OFFICE_PYTHON" ]; then echo "$AI_OFFICE_PYTHON"; return 0; fi
    if [ -n "${ALL1_PYTHON:-}" ] && [ -x "$ALL1_PYTHON" ]; then echo "$ALL1_PYTHON"; return 0; fi
    local p
    for p in python3 python; do
      if co_lenh "$p" && "$p" -c 'import numpy, cv2, faster_whisper, edge_tts' >/dev/null 2>&1; then
        command -v "$p"
        return 0
      fi
    done
  elif [ -x "$VENV_PY" ]; then
    echo "$VENV_PY"
    return 0
  fi
  return 0
}

nhap_duoc() { [ -n "$1" ] && "$1" -c "$2" >/dev/null 2>&1; }

vanphong_core_dung_thu_muc() {
  local py="$1"
  [ -n "$py" ] || return 1
  "$py" -c '
import os, sys
from pathlib import Path
import ai_office, yaml, fastapi, uvicorn, sqlite_vec, onnxruntime, PIL, playwright
from tokenizers import Tokenizer; Tokenizer.enable_padding
mod = Path(os.path.normcase(str(Path(ai_office.__file__).resolve())))
root = Path(os.path.normcase(str(Path(sys.argv[1]).resolve())))
sys.exit(0 if mod.is_relative_to(root) else 2)
' "$ENGINE_ROOT" >/dev/null 2>&1
}

python_de_chay_script() {
  local py
  py="$(python_chon)"
  if [ -n "$py" ]; then echo "$py"; return 0; fi
  if co_lenh python3; then command -v python3; return 0; fi
  if co_lenh python; then command -v python; return 0; fi
  return 1
}

trang_thai() { # phần -> 0 nếu đã có
  local py
  py="$(python_chon)"
  case "$1" in
    node) co_lenh node && [ "$(node -v | sed 's/^v//; s/[.].*//')" -ge 20 ] ;;
    ffmpeg) { co_lenh ffmpeg && co_lenh ffprobe; } || { [ -x "$TOOLS/ffmpeg/bin/ffmpeg" ] && [ -x "$TOOLS/ffmpeg/bin/ffprobe" ]; } ;;
    python) nhap_duoc "$py" 'import numpy, cv2, faster_whisper, edge_tts' ;;
    python-day-du) nhap_duoc "$py" 'import PIL, scipy, playwright, rembg, yt_dlp, resemblyzer, torch' ;;
    vanphong-core) vanphong_core_dung_thu_muc "$py" ;;
    pixel-office) [ -f "$ENGINE_ROOT/pixel-office/dist/cli.js" ] && [ -f "$ENGINE_ROOT/pixel-office/dist/webview/index.html" ] && [ -d "$ENGINE_ROOT/pixel-office/node_modules/fastify" ] ;;
    git) co_lenh git && co_lenh gh ;;
    zerotts) nhap_duoc "$py" 'import zerotts' ;;
    giong-doc) nhap_duoc "$py" 'import edge_tts' ;;
    *) return 1 ;;
  esac
}

in_trang_thai() {
  echo
  echo "Máy: $(hostname) | $OS $ARCH | người dùng $(id -un)"
  echo "Engine: $ENGINE_ROOT | Thư mục công cụ: $AI_OFFICE_HOME"
  if [ -n "${SSH_CONNECTION:-}" ]; then
    echo "CHÚ Ý: đây là phiên SSH. Phần mềm sẽ cài trên máy $(hostname)."
  fi
  echo "Homebrew: $(co_lenh brew && echo có || echo không) | ổ đĩa trống: $(df -h "$HOME" | awk 'NR==2{print $4}')"
  echo
  local p
  for p in node ffmpeg vanphong-core pixel-office python python-day-du git giong-doc zerotts; do
    if trang_thai "$p"; then
      printf '  [ OK ]  %s\n' "$p"
    else
      printf '  [THIẾU] %s\n' "$p"
    fi
  done
  echo
}

cai_uv() {
  [ -x "$TOOLS/uv/uv" ] && return 0
  local dich ten url sha
  if [ "$HE" = mac ]; then
    dich="$( [ "$KT" = arm64 ] && echo aarch64 || echo x86_64 )-apple-darwin"
  else
    dich="$( [ "$KT" = arm64 ] && echo aarch64 || echo x86_64 )-unknown-linux-gnu"
  fi
  read -r ten url sha < <(tai_san_github astral-sh/uv "^uv-$dich[.]tar[.]gz$")
  [ -n "${sha:-}" ] || { ghi "Không lấy được mã SHA256 của uv"; return 1; }
  ghi "Tải $ten từ github.com/astral-sh/uv (kiểm SHA256)"
  tai_da_kiem "$url" "$sha" "$TAI/$ten" || return 1
  mkdir -p "$TOOLS/uv" && tar -xzf "$TAI/$ten" -C "$TOOLS/uv" --strip-components 1
}

uv_chay() {
  cai_uv || return 1
  UV_PYTHON_INSTALL_DIR="$AI_OFFICE_HOME/python" \
  UV_PYTHON_BIN_DIR="$AI_OFFICE_HOME/python/bin" \
  UV_CACHE_DIR="$AI_OFFICE_HOME/cache" \
  UV_PYTHON_PREFERENCE=only-managed \
  "$TOOLS/uv/uv" "$@"
}

python_moi_truong() {
  local py
  py="$(python_chon)"
  if [ -z "$py" ]; then
    ghi "Cài Python 3.12 riêng cho VanPhongAI (không đụng Python đang có trên máy)" >&2
    uv_chay python install 3.12 >&2 || return 1
    uv_chay venv "$VENV" --python 3.12 --seed >&2 || return 1
    py="$VENV_PY"
    them_path "$VENV/bin" >&2
  fi
  dat_bien AI_OFFICE_HOME "$AI_OFFICE_HOME" >&2
  dat_bien AI_OFFICE_ENGINE_ROOT "$ENGINE_ROOT" >&2
  dat_bien AI_OFFICE_PYTHON "$py" >&2
  dat_bien ALL1_PYTHON "$py" >&2
  echo "$py"
}

cai_node() {
  mkdir -p "$TOOLS" "$TAI"
  local v ten sha
  v="$(curl -fsSL https://nodejs.org/dist/index.json | tr '{' '\n' | grep -v '"lts":false' | grep -o '"version":"v[0-9.]*"' | head -n1 | cut -d'"' -f4)"
  [ -n "$v" ] || { ghi "Không tìm thấy bản Node.js LTS"; return 1; }
  if [ "$HE" = mac ]; then
    ten="node-$v-darwin-$KT.tar.gz"
  else
    ten="node-$v-linux-$KT.tar.gz"
  fi
  sha="$(curl -fsSL "https://nodejs.org/dist/$v/SHASUMS256.txt" | awk -v t="$ten" '$2==t{print $1}')"
  [ -n "$sha" ] || { ghi "SHASUMS256.txt không có $ten"; return 1; }
  ghi "Tải Node.js $v từ nodejs.org (kiểm SHA256)"
  tai_da_kiem "https://nodejs.org/dist/$v/$ten" "$sha" "$TAI/$ten" || return 1
  rm -rf "$TOOLS/node" && mkdir -p "$TOOLS/node" && tar -xzf "$TAI/$ten" -C "$TOOLS/node" --strip-components 1 || return 1
  them_path "$TOOLS/node/bin"
}

cai_ffmpeg() {
  if [ "$HE" = mac ]; then
    if co_lenh brew; then
      ghi "Cài ffmpeg bằng Homebrew"
      brew install ffmpeg
      return $?
    fi
    ghi "macOS chưa có Homebrew. Mở https://brew.sh rồi chạy lại script."
    return 1
  fi
  local ten url sha m
  m="$( [ "$KT" = arm64 ] && echo linuxarm64 || echo linux64 )"
  read -r ten url sha < <(tai_san_github BtbN/FFmpeg-Builds "^ffmpeg-n[0-9.]+-latest-$m-gpl-[0-9.]+[.]tar[.]xz$")
  [ -n "${sha:-}" ] || { ghi "Không lấy được mã SHA256 của FFmpeg"; return 1; }
  ghi "Tải $ten từ github.com/BtbN/FFmpeg-Builds (kiểm SHA256)"
  tai_da_kiem "$url" "$sha" "$TAI/$ten" || return 1
  rm -rf "$TOOLS/ffmpeg" && mkdir -p "$TOOLS/ffmpeg" && tar -xJf "$TAI/$ten" -C "$TOOLS/ffmpeg" --strip-components 1 || return 1
  them_path "$TOOLS/ffmpeg/bin"
}

cai_git() {
  local thieu_git=0
  if ! co_lenh git; then
    if [ "$HE" = mac ]; then
      ghi "Thiếu Git. Chạy lệnh: xcode-select --install"
    else
      ghi "Thiếu Git. Chạy lệnh: sudo apt install -y git (hoặc sudo dnf install -y git)"
    fi
    thieu_git=1
  fi
  if co_lenh gh && [ "${ALL1_TAI_MOI:-0}" != 1 ]; then return "$thieu_git"; fi
  local ten url sha m
  if [ "$HE" = mac ]; then
    m="macOS_$( [ "$KT" = arm64 ] && echo arm64 || echo amd64 )[.]zip"
  else
    m="linux_$( [ "$KT" = arm64 ] && echo arm64 || echo amd64 )[.]tar[.]gz"
  fi
  read -r ten url sha < <(tai_san_github cli/cli "^gh_[0-9.]+_$m$")
  [ -n "${sha:-}" ] || { ghi "Không lấy được mã SHA256 của GitHub CLI"; return 1; }
  ghi "Tải $ten từ github.com/cli/cli (kiểm SHA256)"
  tai_da_kiem "$url" "$sha" "$TAI/$ten" || return 1
  rm -rf "$TOOLS/gh" && mkdir -p "$TOOLS/gh"
  case "$ten" in
    *.zip)
      local tam="$TAI/gh-tam"
      rm -rf "$tam" && mkdir -p "$tam"
      unzip -q "$TAI/$ten" -d "$tam" && mv "$tam"/*/* "$TOOLS/gh/" || return 1
      ;;
    *)
      tar -xzf "$TAI/$ten" -C "$TOOLS/gh" --strip-components 1 || return 1
      ;;
  esac
  them_path "$TOOLS/gh/bin"
  return "$thieu_git"
}

cai_vanphong_core() {
  local py
  py="$(python_moi_truong)" || return 1
  [ -f "$ENGINE_ROOT/pyproject.toml" ] || { ghi "Không tìm thấy $ENGINE_ROOT/pyproject.toml"; return 1; }
  dat_bien AI_OFFICE_ENGINE_ROOT "$ENGINE_ROOT"
  ghi "Cài lõi VanPhongAI [neural,web,creative] vào $py"
  uv_chay pip install --python "$py" -e "${ENGINE_ROOT}[neural,web,creative]"
}

cai_pixel_office() {
  nap_path_all1
  local pixel_dir="$ENGINE_ROOT/pixel-office"
  [ -f "$pixel_dir/package.json" ] || { ghi "Không tìm thấy $pixel_dir/package.json"; return 1; }
  if ! co_lenh npm; then
    ghi "Chưa có npm trên PATH — tự động cài Node.js LTS portable trước khi cài Pixel Office..."
    cai_node || return 1
    nap_path_all1
    co_lenh npm || { ghi "Đã cài Node.js nhưng vẫn chưa tìm thấy npm trên PATH."; return 1; }
  fi
  local has_prebuilt=0 has_sources=0
  if [ -f "$pixel_dir/dist/cli.js" ] && [ -f "$pixel_dir/dist/webview/index.html" ]; then
    has_prebuilt=1
  fi
  if [ -f "$pixel_dir/esbuild.js" ] && [ -d "$pixel_dir/server" ]; then
    has_sources=1
  fi
  if [ "$has_prebuilt" -eq 1 ] && [ "$has_sources" -eq 0 ]; then
    if [ "${ALL1_TAI_MOI:-0}" = 1 ] && [ -d "$pixel_dir/node_modules" ]; then
      ghi "Gỡ node_modules cũ tại $pixel_dir để cài mới gói runtime (--omit=dev)..."
      rm -rf "$pixel_dir/node_modules"
    fi
    if [ "${ALL1_TAI_MOI:-0}" = 1 ] || [ ! -d "$pixel_dir/node_modules/fastify" ]; then
      ghi "Gói .zip dựng sẵn (dist/): chỉ cài gói runtime (--omit=dev) tại $pixel_dir"
      ( cd "$pixel_dir" && npm install --omit=dev --ignore-scripts --workspaces=false --no-save ) || return 1
    else
      ghi "Pixel Office đã dựng sẵn và đủ gói runtime Fastify, bỏ qua bước cài lại."
    fi
    return 0
  fi
  if [ "$has_prebuilt" -eq 1 ] && [ "${ALL1_TAI_MOI:-0}" != 1 ]; then
    if [ ! -d "$pixel_dir/node_modules/fastify" ]; then
      ghi "Phát hiện Pixel Office đã dựng sẵn (dist/); chỉ cài gói runtime (--omit=dev) tại $pixel_dir"
      ( cd "$pixel_dir" && npm install --omit=dev --ignore-scripts --workspaces=false --no-save ) || return 1
    else
      ghi "Pixel Office đã dựng sẵn và đủ gói runtime Fastify, bỏ qua bước build lại."
    fi
    return 0
  fi
  if [ "$has_sources" -eq 0 ]; then
    ghi "Thiếu cả pixel-office/dist dựng sẵn lẫn mã nguồn build (esbuild.js / server/) tại $pixel_dir"
    return 1
  fi
  if [ "${ALL1_TAI_MOI:-0}" = 1 ] || [ ! -d "$pixel_dir/node_modules" ]; then
    ( cd "$pixel_dir" && npm install ) || return 1
  fi
  ( cd "$pixel_dir" && npm run build )
}

dang_ky_plugin() {
  local mkt="$ENGINE_ROOT/.claude-plugin/marketplace.json"
  local plg="$ENGINE_ROOT/.claude-plugin/plugin.json"
  if [ ! -f "$mkt" ] || [ ! -f "$plg" ]; then
    ghi "LỖI: Thiếu .claude-plugin/marketplace.json hoặc .claude-plugin/plugin.json tại $ENGINE_ROOT."
    return 1
  fi

  local plugin_source_dir="$ENGINE_ROOT"
  if [ -d "$ENGINE_ROOT/agents" ] || [ -f "$ENGINE_ROOT/.mcp.json" ]; then
    local packager="$ENGINE_ROOT/scripts/package_release.py"
    if [ ! -f "$packager" ]; then
      ghi "LỖI: Phát hiện kho Git có agents/ hoặc .mcp.json gốc nhưng thiếu scripts/package_release.py tại $ENGINE_ROOT."
      return 1
    fi
    local py_stage
    py_stage="$(python_de_chay_script || true)"
    if [ -z "$py_stage" ]; then
      ghi "LỖI: Không tìm thấy Python để dựng thư mục plugin sạch (package_release.py --extract-to)."
      return 1
    fi
    local staged_dir="$AI_OFFICE_HOME/plugin-src"
    buoc "Phát hiện kho Git phát triển — lọc cây plugin sạch vào $staged_dir"
    local out_stage rc_stage=0
    out_stage="$("$py_stage" "$packager" --repo-root "$ENGINE_ROOT" --extract-to "$staged_dir" 2>&1)" || rc_stage=$?
    if [ "$rc_stage" -ne 0 ]; then
      ghi "LỖI: Không thể dựng cây plugin sạch tại $staged_dir (mã $rc_stage): $out_stage"
      return 1
    fi
    plugin_source_dir="$staged_dir"
  fi

  if ! co_lenh claude; then
    buoc "Đăng ký Plugin nội bộ (vanphong-ai): chưa thấy lệnh claude trên PATH"
    ghi "Claude Desktop: mở Plugins -> Add local marketplace -> chọn thư mục $plugin_source_dir"
    ghi "Claude Code CLI (sau khi cài): claude plugin marketplace add \"$plugin_source_dir\" && claude plugin install vanphong-ai@vanphong-ai"
    return 0
  fi

  buoc "Đăng ký Plugin nội bộ vanphong-ai từ $plugin_source_dir"
  local out_rm rc_rm=0 out_add rc_add=0 out_inst rc_inst=0 out_upd rc_upd=0
  out_rm="$(claude plugin marketplace remove vanphong-ai 2>&1)" || rc_rm=$?
  if [ "$rc_rm" -eq 0 ]; then
    ghi "Đã gỡ liên kết local marketplace cũ (vanphong-ai) để trỏ sang phiên bản mới."
  elif [ -n "$out_rm" ] && ! printf '%s' "$out_rm" | grep -qiE 'not found|not installed|does not exist|không tìm thấy|chưa có'; then
    ghi "Ghi chú marketplace remove (mã $rc_rm): $out_rm"
  fi

  out_add="$(claude plugin marketplace add "$plugin_source_dir" 2>&1)" || rc_add=$?
  if [ "$rc_add" -ne 0 ]; then
    ghi "LỖI: claude plugin marketplace add thất bại (mã $rc_add): $out_add"
    return 1
  fi
  ghi "Đã thêm local marketplace: $plugin_source_dir"

  out_inst="$(claude plugin install vanphong-ai@vanphong-ai 2>&1)" || rc_inst=$?
  if [ "$rc_inst" -eq 0 ] && ! printf '%s' "$out_inst" | grep -qiE 'already|exists|đã tồn tại'; then
    ghi "Đã cài plugin vanphong-ai@vanphong-ai thành công."
    return 0
  elif printf '%s' "$out_inst" | grep -qiE 'already|exists|đã tồn tại' || { [ "$rc_inst" -ne 0 ] && printf '%s' "$out_inst" | grep -qiE 'installed|đã cài'; }; then
    ghi "Plugin vanphong-ai@vanphong-ai đã cài trước đó — chạy cập nhật để trỏ sang $plugin_source_dir..."
    out_upd="$(claude plugin update vanphong-ai@vanphong-ai 2>&1)" || rc_upd=$?
    if [ "$rc_upd" -eq 0 ]; then
      ghi "Đã cập nhật plugin vanphong-ai@vanphong-ai thành công."
      return 0
    fi
    ghi "LỖI: claude plugin update vanphong-ai@vanphong-ai thất bại (mã $rc_upd): $out_upd"
    return 1
  else
    ghi "LỖI: claude plugin install vanphong-ai@vanphong-ai thất bại (mã $rc_inst): $out_inst"
    ghi "Nếu cần gắn thủ công trên Claude Desktop: Plugins -> Add local marketplace -> chọn thư mục $plugin_source_dir"
    return 1
  fi
}

cai_phan() {
  local py
  case "$1" in
    node) cai_node ;;
    ffmpeg) cai_ffmpeg ;;
    vanphong-core) cai_vanphong_core ;;
    pixel-office) cai_pixel_office ;;
    python)
      py="$(python_moi_truong)" || return 1
      ghi "Cài thư viện video cơ bản vào $py: ${GOI_PY[*]}"
      uv_chay pip install --python "$py" "${GOI_PY[@]}"
      ;;
    python-day-du)
      py="$(python_moi_truong)" || return 1
      ghi "Cài torch bản chạy bằng CPU"
      if [ "$HE" = linux ]; then
        uv_chay pip install --python "$py" torch --index-url https://download.pytorch.org/whl/cpu || return 1
      else
        uv_chay pip install --python "$py" torch || return 1
      fi
      ghi "Cài thư viện video đầy đủ: ${GOI_PY_DAY_DU[*]} resemblyzer"
      uv_chay pip install --python "$py" "${GOI_PY_DAY_DU[@]}" || return 1
      uv_chay pip install --python "$py" --no-deps resemblyzer
      ;;
    git) cai_git ;;
    zerotts)
      py="$(python_moi_truong)" || return 1
      ghi "Cài zerotts (khoảng 900 MB giọng đọc tải ở lần đọc đầu)"
      uv_chay pip install --python "$py" zerotts
      ;;
    giong-doc)
      py="$(python_moi_truong)" || return 1
      ghi "Cài giọng đọc edge-tts $PHIEN_BAN_EDGE_TTS vào $py (lời đọc gửi tới dịch vụ đọc của Microsoft Edge, cần mạng)"
      uv_chay pip install --python "$py" "${GOI_GIONG_DOC[@]}"
      ;;
    *) echo "Không biết phần '$1'"; return 1 ;;
  esac
}

go_cong_cu() {
  [ -f "$AI_OFFICE_HOME/.ai-office-cai-dat" ] || {
    echo "$AI_OFFICE_HOME thiếu tệp đánh dấu .ai-office-cai-dat; từ chối xoá."
    exit 1
  }
  rm -rf "$TOOLS" "$VENV" "$AI_OFFICE_HOME/python" "$AI_OFFICE_HOME/cache" "$TAI" "$AI_OFFICE_HOME/.ai-office-cai-dat"
  local f
  for f in "$HOME/.zshrc" "$HOME/.bashrc"; do
    if [ -f "$f" ]; then
      sed -i.bak '/# ai-office-cai-dat$/d' "$f" && rm -f "$f.bak"
    fi
  done
  echo "Đã gỡ công cụ portable tại $AI_OFFICE_HOME (giữ nguyên workspaces.json và secrets/ nếu có)."
}

LENH="${1:-kiem}"
shift || true
case "$LENH" in
  kiem) in_trang_thai; exit 0 ;;
  dang-ky-plugin) dang_ky_plugin; exit $? ;;
  go) go_cong_cu; exit 0 ;;
  0) PHAN=(vanphong-core pixel-office) ;;
  1) PHAN=(node vanphong-core pixel-office)
     if [ "${AI_OFFICE_KHONG_VIDEO:-0}" != 1 ]; then PHAN+=(ffmpeg giong-doc); fi ;;
  2) PHAN=(ffmpeg python vanphong-core) ;;
  3) PHAN=(ffmpeg python python-day-du node vanphong-core pixel-office) ;;
  4) PHAN=(ffmpeg python python-day-du node git vanphong-core pixel-office) ;;
  phan)
    PHAN=()
    for p in "$@"; do
      if [ "$p" = video-co-ban ]; then PHAN+=(ffmpeg giong-doc); else PHAN+=("$p"); fi
    done ;;
  *) echo "Dùng: bash cai-dat.sh kiem|0|1|2|3|4|phan <tên...>|dang-ky-plugin|go"; exit 2 ;;
esac

mkdir -p "$TOOLS" "$TAI"
echo "Thư mục công cụ do deploy/windows-vps/cai-dat.sh tạo. Gỡ: bash cai-dat.sh go" > "$AI_OFFICE_HOME/.ai-office-cai-dat"

for p in "${PHAN[@]}"; do
  if trang_thai "$p" && [ "${ALL1_TAI_MOI:-0}" != 1 ]; then
    buoc "$p : đã có, bỏ qua"
    continue
  fi
  buoc "$p : đang cài"
  if ! ( cai_phan "$p" ); then
    LOI=$((LOI + 1))
    ghi "LỖI khi cài $p. Xem dòng ở trên."
  fi
  nap_path_all1
done
rm -rf "$TAI"

nap_path_all1
in_trang_thai

PY="$(python_chon)"
KIEM="$ENGINE_ROOT/templates/skills/autovideo/scripts/kiem_moi_truong.py"
if [ -n "$PY" ]; then
  dat_bien AI_OFFICE_HOME "$AI_OFFICE_HOME"
  dat_bien AI_OFFICE_ENGINE_ROOT "$ENGINE_ROOT"
  dat_bien AI_OFFICE_PYTHON "$PY"
  dat_bien ALL1_PYTHON "$PY"
fi
if [ -n "$PY" ] && [ -f "$KIEM" ]; then
  buoc "Kiểm môi trường Autovideo bằng $PY"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 "$PY" "$KIEM" || true
  echo "Python của VanPhongAI: $PY (biến AI_OFFICE_PYTHON)"
fi
if [ "${AI_OFFICE_DANG_KY_PLUGIN:-0}" = 1 ]; then
  if ! dang_ky_plugin; then
    LOI=$((LOI + 1))
  fi
fi
echo "Kiểm tra nhanh: ./bin/ai-office doctor --audit-safety  và  ./bin/ai-office video check-env"
if [ "$LOI" -gt 0 ]; then
  echo "Có $LOI phần lỗi, xem dòng LỖI ở trên."
  exit 1
fi
exit 0
