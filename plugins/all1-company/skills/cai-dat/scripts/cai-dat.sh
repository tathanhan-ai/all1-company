#!/usr/bin/env bash
# Cài phần mềm cho gói all1-company trên macOS và Linux, không cần sudo.
# Mọi thứ đặt trong ~/.all1 (đổi bằng ALL1_HOME):
#   tools/node   Node.js LTS từ nodejs.org (kiểm SHASUMS256.txt)
#   tools/uv     uv từ github.com/astral-sh/uv (kiểm SHA256 của GitHub)
#   tools/gh     GitHub CLI từ github.com/cli/cli (kiểm SHA256 của GitHub)
#   tools/ffmpeg Linux: FFmpeg GPL từ github.com/BtbN/FFmpeg-Builds; macOS: dùng Homebrew nếu có
#   python, venv Python 3.12 do uv cài, môi trường riêng của ALL1
# Git trên macOS/Linux đi kèm hệ điều hành hoặc trình quản lý gói: script chỉ in đúng một lệnh để người dùng tự chạy.
#
# Dùng:
#   bash cai-dat.sh kiem          chỉ kiểm, không thay đổi gì
#   bash cai-dat.sh 1|2|3|4       cài theo mức (xem SKILL.md)
#   bash cai-dat.sh phan node ffmpeg python python-day-du git zerotts videoflow
#   bash cai-dat.sh go            gỡ mọi thứ script này đã cài
# Biến môi trường: ALL1_HOME (thư mục cài), ALL1_KHONG_SUA_PATH=1 (không ghi ~/.zshrc, ~/.bashrc), ALL1_TAI_MOI=1.
set -euo pipefail

ALL1_HOME="${ALL1_HOME:-$HOME/.all1}"
TOOLS="$ALL1_HOME/tools"
VENV="$ALL1_HOME/venv"
VENV_PY="$VENV/bin/python"
TAI="$ALL1_HOME/tai-ve"
OS="$(uname -s)"
ARCH="$(uname -m)"
GOI_PY=(numpy "opencv-python-headless==4.10.0.84" faster-whisper edge-tts)
# resemblyzer cài riêng với --no-deps: webrtcvad của nó cần trình biên dịch C; webrtcvad-wheels là bản dựng sẵn cùng tên mô-đun.
GOI_PY_DAY_DU=(pillow scipy playwright rembg yt-dlp librosa webrtcvad-wheels)
LOI=0

buoc() { printf '==> %s\n' "$*"; }
ghi() { printf '    %s\n' "$*"; }
co_lenh() { command -v "$1" >/dev/null 2>&1; }

case "$OS" in
  Darwin) HE=mac ;;
  Linux) HE=linux ;;
  *) echo "Hệ điều hành $OS: trên Windows dùng cai-dat.ps1"; exit 2 ;;
esac
case "$ARCH" in
  arm64|aarch64) KT=arm64 ;;
  x86_64|amd64) KT=x64 ;;
  *) echo "Kiến trúc $ARCH chưa hỗ trợ"; exit 2 ;;
esac

sha256() { if co_lenh sha256sum; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }

tai_da_kiem() { # url sha đích
  local lan
  for lan in 1 2; do
    if curl -fsSL "$1" -o "$3" && [ "$(sha256 "$3")" = "$2" ]; then return 0; fi
    rm -f "$3"; ghi "Lần tải $lan lỗi hoặc mã SHA256 không khớp: $1"
  done
  return 1
}

tai_san_github() { # repo mẫu-regex -> in "tên url sha"
  local json
  json="$(curl -fsSL -H 'User-Agent: all1-cai-dat' "https://api.github.com/repos/$1/releases/latest")"
  # API trả JSON trên một dòng: tách theo dấu phẩy để mỗi khoá nằm một dòng.
  printf '%s\n' "$json" | tr ',' '\n' | awk -v m="$2" '
    /"name":/ { n=$0; sub(/.*"name": *"/, "", n); sub(/".*/, "", n); cur=n; d="" }
    /"digest":/ { d=$0; sub(/.*"sha256:/, "", d); sub(/".*/, "", d); if (length(d) != 64) d="" }
    /"browser_download_url":/ { u=$0; sub(/.*"browser_download_url": *"/, "", u); sub(/".*/, "", u); if (cur ~ m && d != "") print cur, u, d }' | sort -V | tail -n1
}

them_path() { # thư mục
  case ":$PATH:" in *":$1:"*) ;; *) PATH="$1:$PATH" ;; esac
  [ "${ALL1_KHONG_SUA_PATH:-0}" = 1 ] && return 0
  local f dong="export PATH=\"$1:\$PATH\" # all1-cai-dat"
  for f in "$HOME/.zshrc" "$HOME/.bashrc"; do
    [ -f "$f" ] || [ "$f" = "$HOME/.zshrc" -a "$HE" = mac ] || continue
    grep -qF "$dong" "$f" 2>/dev/null || printf '%s\n' "$dong" >> "$f"
  done
}

dat_bien() { # tên giá-trị
  export "$1=$2"
  [ "${ALL1_KHONG_SUA_PATH:-0}" = 1 ] && return 0
  local f dong="export $1=\"$2\" # all1-cai-dat"
  for f in "$HOME/.zshrc" "$HOME/.bashrc"; do
    [ -f "$f" ] || [ "$f" = "$HOME/.zshrc" -a "$HE" = mac ] || continue
    sed -i.bak "/^export $1=.*# all1-cai-dat$/d" "$f" 2>/dev/null && rm -f "$f.bak"
    printf '%s\n' "$dong" >> "$f"
  done
}

python_chon() {
  if [ -x "$VENV_PY" ]; then echo "$VENV_PY"; return; fi
  [ "${ALL1_TAI_MOI:-0}" = 1 ] && return
  local p
  for p in python3 python; do
    if co_lenh "$p" && "$p" -c 'import numpy, cv2, faster_whisper, edge_tts' >/dev/null 2>&1; then command -v "$p"; return 0; fi
  done
  return 0
}

nhap_duoc() { [ -n "$1" ] && "$1" -c "$2" >/dev/null 2>&1; }

videoflow_app() {
  if [ "$HE" = mac ]; then
    for p in "$HOME/Applications/TTA VideoFlow.app/Contents/MacOS/tta-videoflow" "/Applications/TTA VideoFlow.app/Contents/MacOS/tta-videoflow" "$ALL1_HOME/apps/TTA VideoFlow.app/Contents/MacOS/tta-videoflow"; do
      [ -x "$p" ] && { echo "$p"; return 0; }
    done
  else
    for p in "$ALL1_HOME/apps/tta-videoflow/tta-videoflow" "$HOME/.local/bin/tta-videoflow"; do
      [ -x "$p" ] && { echo "$p"; return 0; }
    done
  fi
  return 1
}

videoflow_mcp() {
  for p in "$TOOLS/videoflow-mcp/tta-videoflow-mcp" "$HOME/TTA-VideoFlow-MCP/tta-videoflow-mcp"; do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done
  return 1
}

trang_thai() { # phần -> 0 nếu đã có
  local py; py="$(python_chon)"
  case "$1" in
    node) co_lenh node && [ "$(node -v | sed 's/^v//; s/[.].*//')" -ge 20 ] ;;
    ffmpeg) co_lenh ffmpeg && co_lenh ffprobe ;;
    python) nhap_duoc "$py" 'import numpy, cv2, faster_whisper, edge_tts' ;;
    python-day-du) nhap_duoc "$py" 'import PIL, scipy, playwright, rembg, yt_dlp, resemblyzer, torch' ;;
    git) co_lenh git && co_lenh gh ;;
    zerotts) nhap_duoc "$py" 'import zerotts' ;;
    videoflow) videoflow_app >/dev/null 2>&1 && videoflow_mcp >/dev/null 2>&1 ;;
  esac
}

in_trang_thai() {
  echo
  echo "Máy: $(hostname) | $OS $ARCH | người dùng $(id -un) | thư mục ALL1: $ALL1_HOME"
  if [ -n "${SSH_CONNECTION:-}" ]; then echo "CHÚ Ý: đây là phiên SSH. Phần mềm sẽ cài trên máy $(hostname), không phải máy bạn đang ngồi."; fi
  echo "Homebrew: $(co_lenh brew && echo có || echo không) | ổ đĩa trống: $(df -h "$HOME" | awk 'NR==2{print $4}')"
  echo
  local p
  for p in node ffmpeg python python-day-du git zerotts videoflow; do
    if trang_thai "$p"; then printf '  [ OK ]  %s\n' "$p"; else printf '  [THIẾU] %s\n' "$p"; fi
  done
  echo
}

cai_uv() {
  [ -x "$TOOLS/uv/uv" ] && return 0
  local dich ten url sha
  if [ "$HE" = mac ]; then dich="$( [ "$KT" = arm64 ] && echo aarch64 || echo x86_64 )-apple-darwin"
  else dich="$( [ "$KT" = arm64 ] && echo aarch64 || echo x86_64 )-unknown-linux-gnu"; fi
  read -r ten url sha < <(tai_san_github astral-sh/uv "^uv-$dich[.]tar[.]gz$")
  [ -n "${sha:-}" ] || { ghi "Không lấy được mã SHA256 của uv"; return 1; }
  ghi "Tải $ten từ github.com/astral-sh/uv"
  tai_da_kiem "$url" "$sha" "$TAI/$ten" || return 1
  mkdir -p "$TOOLS/uv" && tar -xzf "$TAI/$ten" -C "$TOOLS/uv" --strip-components 1
}

uv_chay() {
  cai_uv || return 1
  UV_PYTHON_INSTALL_DIR="$ALL1_HOME/python" UV_PYTHON_BIN_DIR="$ALL1_HOME/python/bin" UV_CACHE_DIR="$ALL1_HOME/cache" UV_PYTHON_PREFERENCE=only-managed "$TOOLS/uv/uv" "$@"
}

python_all1() { # in đường dẫn Python nhận thư viện
  local py; py="$(python_chon)"
  if [ -z "$py" ]; then
    ghi "Cài Python 3.12 riêng cho ALL1 (không đụng Python đang có trên máy)" >&2
    uv_chay python install 3.12 >&2 || return 1
    uv_chay venv "$VENV" --python 3.12 --seed >&2 || return 1
    py="$VENV_PY"
    them_path "$VENV/bin" >&2
  fi
  dat_bien ALL1_HOME "$ALL1_HOME" >&2
  dat_bien ALL1_PYTHON "$py" >&2
  echo "$py"
}

cai_node() {
  local v ten sha
  v="$(curl -fsSL https://nodejs.org/dist/index.json | tr '{' '\n' | grep -v '"lts":false' | grep -o '"version":"v[0-9.]*"' | head -n1 | cut -d'"' -f4)"
  [ -n "$v" ] || { ghi "Không tìm thấy bản Node.js LTS"; return 1; }
  if [ "$HE" = mac ]; then ten="node-$v-darwin-$KT.tar.gz"; else ten="node-$v-linux-$KT.tar.gz"; fi
  sha="$(curl -fsSL "https://nodejs.org/dist/$v/SHASUMS256.txt" | awk -v t="$ten" '$2==t{print $1}')"
  [ -n "$sha" ] || { ghi "SHASUMS256.txt không có $ten"; return 1; }
  ghi "Tải Node.js $v từ nodejs.org"
  tai_da_kiem "https://nodejs.org/dist/$v/$ten" "$sha" "$TAI/$ten" || return 1
  rm -rf "$TOOLS/node"; mkdir -p "$TOOLS/node" && tar -xzf "$TAI/$ten" -C "$TOOLS/node" --strip-components 1 || return 1
  them_path "$TOOLS/node/bin"
}

cai_ffmpeg() {
  if [ "$HE" = mac ]; then
    if co_lenh brew; then ghi "Cài ffmpeg bằng Homebrew"; brew install ffmpeg; return $?; fi
    ghi "macOS chưa có Homebrew. Mở https://brew.sh, dán lệnh cài ở đó vào Terminal (cần mật khẩu máy), rồi chạy lại script."
    return 1
  fi
  local ten url sha m
  m="$( [ "$KT" = arm64 ] && echo linuxarm64 || echo linux64 )"
  read -r ten url sha < <(tai_san_github BtbN/FFmpeg-Builds "^ffmpeg-n[0-9.]+-latest-$m-gpl-[0-9.]+[.]tar[.]xz$")
  [ -n "${sha:-}" ] || { ghi "Không lấy được mã SHA256 của FFmpeg"; return 1; }
  ghi "Tải $ten từ github.com/BtbN/FFmpeg-Builds"
  tai_da_kiem "$url" "$sha" "$TAI/$ten" || return 1
  rm -rf "$TOOLS/ffmpeg"; mkdir -p "$TOOLS/ffmpeg" && tar -xJf "$TAI/$ten" -C "$TOOLS/ffmpeg" --strip-components 1 || return 1
  them_path "$TOOLS/ffmpeg/bin"
}

cai_git() {
  local thieu_git=0
  if ! co_lenh git; then
    if [ "$HE" = mac ]; then ghi "Thiếu Git. Bạn chạy một lệnh này rồi bấm Install:  xcode-select --install"
    else ghi "Thiếu Git. Bạn chạy một lệnh này:  sudo apt install -y git   (Fedora: sudo dnf install -y git)"; fi
    thieu_git=1
  fi
  if co_lenh gh && [ "${ALL1_TAI_MOI:-0}" != 1 ]; then return "$thieu_git"; fi
  local ten url sha m
  if [ "$HE" = mac ]; then m="macOS_$( [ "$KT" = arm64 ] && echo arm64 || echo amd64 )[.]zip"
  else m="linux_$( [ "$KT" = arm64 ] && echo arm64 || echo amd64 )[.]tar[.]gz"; fi
  read -r ten url sha < <(tai_san_github cli/cli "^gh_[0-9.]+_$m$")
  [ -n "${sha:-}" ] || { ghi "Không lấy được mã SHA256 của GitHub CLI"; return 1; }
  ghi "Tải $ten từ github.com/cli/cli"
  tai_da_kiem "$url" "$sha" "$TAI/$ten" || return 1
  rm -rf "$TOOLS/gh"; mkdir -p "$TOOLS/gh"
  case "$ten" in
    *.zip) local tam="$TAI/gh-tam"; rm -rf "$tam"; mkdir -p "$tam"; unzip -q "$TAI/$ten" -d "$tam" && mv "$tam"/*/* "$TOOLS/gh/" || return 1 ;;
    *) tar -xzf "$TAI/$ten" -C "$TOOLS/gh" --strip-components 1 || return 1 ;;
  esac
  them_path "$TOOLS/gh/bin"
  return "$thieu_git"
}

cai_videoflow() {
  local vf_repo="${ALL1_VIDEOFLOW_REPO:-T-Thanh-An-Group/TTA-VideoFlow}"
  local vf_tag="${ALL1_VIDEOFLOW_TAG:-}"
  local script_dir plugin_root mcp_pkg mcp_dir plat arch_name sub
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  plugin_root="$(cd "$script_dir/../../.." && pwd)"
  mcp_pkg="$plugin_root/mcp/tta-videoflow"
  mcp_dir="$TOOLS/videoflow-mcp"

  if [ "$HE" = mac ]; then
    plat="macos"; arch_name="$( [ "$KT" = arm64 ] && echo arm64 || echo x86_64 )"
    sub="macos-$( [ "$KT" = arm64 ] && echo arm64 || echo x64 )"
  else
    plat="linux"; arch_name="$( [ "$KT" = arm64 ] && echo aarch64 || echo x86_64 )"
    sub="linux-$( [ "$KT" = arm64 ] && echo arm64 || echo x64 )"
  fi

  # 1. MCP: uu tien ban dong goi san trong plugin; chua co binary cho kien truc nay thi tai tu GitHub Releases.
  if [ -x "$mcp_pkg/bin/$sub/tta-videoflow-mcp" ]; then
    ghi "Cài MCP tta-videoflow từ gói plugin vào $mcp_dir"
    bash "$mcp_pkg/install.sh" --install-dir "$mcp_dir" || return 1
  else
    local ep json meta tag name url sha
    ep="$( [ -n "$vf_tag" ] && echo "repos/$vf_repo/releases/tags/$vf_tag" || echo "repos/$vf_repo/releases?per_page=5" )"
    if co_lenh gh && gh auth status >/dev/null 2>&1; then
      json="$(gh api "$ep")" || { ghi "Không đọc được release của $vf_repo"; return 1; }
    else
      json="$(curl -fsSL -H 'User-Agent: all1-cai-dat' "https://api.github.com/$ep")" || { ghi "Không đọc được release của $vf_repo (nếu kho riêng tư hãy chạy: gh auth login)"; return 1; }
    fi
    meta="$(python3 - "$json" "^tta-videoflow-mcp-${plat}-${arch_name}[.]tar[.]gz$" <<'PY'
import json, re, sys
data = json.loads(sys.argv[1])
rel = data[0] if isinstance(data, list) and data else data
pat = re.compile(sys.argv[2])
for a in rel.get("assets", []):
    if pat.match(a.get("name", "")):
        d = a.get("digest") or ""
        if d.startswith("sha256:"):
            print(rel.get("tag_name", ""), a["name"], a["browser_download_url"], d[7:])
            break
PY
)"
    read -r tag name url sha <<< "$meta"
    [ -n "${sha:-}" ] || { ghi "Chưa có gói MCP cho ${plat}-${arch_name} trên $vf_repo (chạy CI release-all1.yml trước)."; return 1; }
    ghi "Tải $name ($tag) từ github.com/$vf_repo"
    if co_lenh gh && gh auth status >/dev/null 2>&1; then
      gh release download "$tag" -R "$vf_repo" -p "$name" -D "$TAI" --clobber || return 1
      [ "$(sha256 "$TAI/$name")" = "$sha" ] || { rm -f "$TAI/$name"; ghi "Mã SHA256 không khớp cho $name"; return 1; }
    else
      tai_da_kiem "$url" "$sha" "$TAI/$name" || return 1
    fi
    local tam="$TAI/mcp-unpack"; rm -rf "$tam"; mkdir -p "$tam"
    tar -xzf "$TAI/$name" -C "$tam" --strip-components 1 || return 1
    cp "$mcp_pkg/mcp-rules.md" "$tam/mcp-rules.md"
    bash "$tam/install.sh" --install-dir "$mcp_dir" || return 1
  fi

  # 2. App TTA VideoFlow
  if videoflow_app >/dev/null 2>&1 && [ "${ALL1_TAI_MOI:-0}" != 1 ]; then
    ghi "Ứng dụng TTA VideoFlow đã có sẵn tại: $(videoflow_app)"
    return 0
  fi
  local app_pat ep json meta tag name url sha
  if [ "$HE" = mac ]; then app_pat="^TTA-VideoFlow-[0-9.]+-macos-${arch_name}[.]dmg$"
  else app_pat="^TTA-VideoFlow-[0-9.]+-linux-${arch_name}[.]tar[.]gz$"; fi
  ep="$( [ -n "$vf_tag" ] && echo "repos/$vf_repo/releases/tags/$vf_tag" || echo "repos/$vf_repo/releases?per_page=5" )"
  if co_lenh gh && gh auth status >/dev/null 2>&1; then
    json="$(gh api "$ep")" || return 1
  else
    json="$(curl -fsSL -H 'User-Agent: all1-cai-dat' "https://api.github.com/$ep")" || { ghi "Kho $vf_repo đang riêng tư: hãy chạy gh auth login trước."; return 1; }
  fi
  meta="$(python3 - "$json" "$app_pat" <<'PY'
import json, re, sys
data = json.loads(sys.argv[1])
rel = data[0] if isinstance(data, list) and data else data
pat = re.compile(sys.argv[2])
for a in rel.get("assets", []):
    if pat.match(a.get("name", "")):
        d = a.get("digest") or ""
        if d.startswith("sha256:"):
            print(rel.get("tag_name", ""), a["name"], a["browser_download_url"], d[7:])
            break
PY
)"
  read -r tag name url sha <<< "$meta"
  [ -n "${sha:-}" ] || { ghi "Chưa có gói App TTA VideoFlow cho ${plat}-${arch_name} trên $vf_repo."; return 1; }
  ghi "Tải $name ($tag) từ github.com/$vf_repo"
  if co_lenh gh && gh auth status >/dev/null 2>&1; then
    gh release download "$tag" -R "$vf_repo" -p "$name" -D "$TAI" --clobber || return 1
    [ "$(sha256 "$TAI/$name")" = "$sha" ] || { rm -f "$TAI/$name"; ghi "Mã SHA256 không khớp cho $name"; return 1; }
  else
    tai_da_kiem "$url" "$sha" "$TAI/$name" || return 1
  fi
  if [ "$HE" = mac ]; then
    local mnt="$TAI/dmg-mnt"; mkdir -p "$mnt" "$HOME/Applications"
    hdiutil attach "$TAI/$name" -nobrowse -quiet -mountpoint "$mnt" || return 1
    rm -rf "$HOME/Applications/TTA VideoFlow.app"
    cp -R "$mnt/TTA VideoFlow.app" "$HOME/Applications/TTA VideoFlow.app"
    hdiutil detach "$mnt" -quiet || true
    ghi "Đã cài TTA VideoFlow tại $HOME/Applications/TTA VideoFlow.app"
  else
    local app_dir="$ALL1_HOME/apps/tta-videoflow"
    rm -rf "$app_dir"; mkdir -p "$app_dir"
    tar -xzf "$TAI/$name" -C "$app_dir" --strip-components 1 || return 1
    them_path "$app_dir"
    ghi "Đã cài TTA VideoFlow tại $app_dir"
  fi
}

cai_phan() {
  local py
  case "$1" in
    node) cai_node ;;
    ffmpeg) cai_ffmpeg ;;
    python) py="$(python_all1)" || return 1; ghi "Cài thư viện vào $py: ${GOI_PY[*]}"; uv_chay pip install --python "$py" "${GOI_PY[@]}" ;;
    python-day-du)
      py="$(python_all1)" || return 1; ghi "Cài torch bản chạy bằng CPU"
      if [ "$HE" = linux ]; then uv_chay pip install --python "$py" torch --index-url https://download.pytorch.org/whl/cpu || return 1
      else uv_chay pip install --python "$py" torch || return 1; fi
      ghi "Cài thư viện: ${GOI_PY_DAY_DU[*]} resemblyzer"; uv_chay pip install --python "$py" "${GOI_PY_DAY_DU[@]}" || return 1
      uv_chay pip install --python "$py" --no-deps resemblyzer ;;
    git) cai_git ;;
    zerotts) py="$(python_all1)" || return 1; ghi "Cài zerotts (khoảng 900 MB giọng đọc tải ở lần đọc đầu)"; uv_chay pip install --python "$py" zerotts ;;
    videoflow) cai_videoflow ;;
    *) echo "Không biết phần '$1'"; return 1 ;;
  esac
}

go_all1() {
  [ -f "$ALL1_HOME/.all1-cai-dat" ] || { echo "$ALL1_HOME không phải thư mục do cai-dat.sh tạo; không xoá"; exit 1; }
  rm -rf "$ALL1_HOME"
  local f
  for f in "$HOME/.zshrc" "$HOME/.bashrc"; do if [ -f "$f" ]; then sed -i.bak '/# all1-cai-dat$/d' "$f" && rm -f "$f.bak"; fi; done
  echo "Đã gỡ $ALL1_HOME và các dòng all1-cai-dat trong ~/.zshrc, ~/.bashrc. Phần mềm cài từ nơi khác không bị đụng tới."
}

LENH="${1:-kiem}"; shift || true
case "$LENH" in
  kiem) in_trang_thai; exit 0 ;;
  go) go_all1; exit 0 ;;
  1) PHAN=(node) ;;
  2) PHAN=(ffmpeg python) ;;
  3) PHAN=(ffmpeg python python-day-du node) ;;
  4) PHAN=(ffmpeg python python-day-du node git) ;;
  phan) PHAN=("$@") ;;
  *) echo "Dùng: bash cai-dat.sh kiem|1|2|3|4|phan <tên...>|go"; exit 2 ;;
esac

mkdir -p "$TOOLS" "$TAI"
echo "Thư mục này do cai-dat.sh của all1-company tạo. Gỡ: bash cai-dat.sh go" > "$ALL1_HOME/.all1-cai-dat"
for p in "${PHAN[@]}"; do
  if trang_thai "$p" && [ "${ALL1_TAI_MOI:-0}" != 1 ]; then buoc "$p : đã có, bỏ qua"; continue; fi
  buoc "$p : đang cài"
  if ! ( cai_phan "$p" ); then LOI=$((LOI+1)); ghi "LỖI khi cài $p. Xem dòng ở trên."; fi
done
rm -rf "$TAI"

# Nạp lại PATH ALL1 cho các bước kiểm phía dưới
for d in "$TOOLS/node/bin" "$TOOLS/ffmpeg/bin" "$TOOLS/gh/bin" "$VENV/bin"; do if [ -d "$d" ]; then PATH="$d:$PATH"; fi; done
in_trang_thai
PY="$(python_chon)"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KIEM="$DIR/../../autovideo/scripts/kiem_moi_truong.py"
if [ -n "$PY" ] && [ -f "$KIEM" ]; then buoc "Kiểm môi trường làm video bằng $PY"; "$PY" "$KIEM" || true; echo "Python của ALL1: $PY (biến ALL1_PYTHON)"; fi
echo "Phiên đang mở: chạy lệnh có dòng nạp lại PATH (xem SKILL.md). Cửa sổ lệnh mới sẽ tự thấy."
if [ "$LOI" -gt 0 ]; then echo "Có $LOI phần lỗi, xem dòng LỖI ở trên."; exit 1; fi
exit 0
