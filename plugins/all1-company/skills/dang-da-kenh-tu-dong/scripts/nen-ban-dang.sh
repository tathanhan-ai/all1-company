#!/usr/bin/env bash
# Nén video để vừa ô tải lên của công cụ trình duyệt (dưới 10 MB).
# Dùng: bash nen-ban-dang.sh <vào.mp4> <ra.mp4> [MB đích, mặc định 8.8]
# Hình vỡ khối thì chạy lại với SCALE=720 (hạ bề ngang còn 720).
set -eu

[ $# -ge 2 ] || { echo "Dùng: bash $0 <vào.mp4> <ra.mp4> [MB đích]"; exit 1; }
IN=$1 OUT=$2 MB=${3:-8.8}
[ -f "$IN" ] || { echo "Không thấy $IN"; exit 1; }
if [ "$IN" -ef "$OUT" ]; then echo "Tệp ra phải khác tệp vào"; exit 1; fi
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "Chưa có ffmpeg/ffprobe trong PATH"; exit 1; }

# tr: ffprobe.exe trên Windows trả dòng kết thúc CRLF
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN" | tr -d '\r')
VB=$(awk -v mb="$MB" -v d="$DUR" 'BEGIN { if (d+0 > 0) printf "%d", (mb*8*1024*1024/d - 96000)/1000; else print 0 }')
[ "$VB" -ge 100 ] || { echo "Bitrate tính ra quá thấp (${VB}k): video quá dài so với ${MB} MB, hoặc không đọc được thời lượng"; exit 1; }

VF="scale=in_range=auto:out_range=tv,format=yuv420p"
[ -z "${SCALE:-}" ] || VF="scale=${SCALE}:-2:in_range=auto:out_range=tv,format=yuv420p"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# /dev/null dùng được cả trên Git Bash (MSYS tự đổi thành NUL cho ffmpeg.exe)
ffmpeg -nostdin -y -loglevel error -i "$IN" -vf "$VF" -c:v libx264 -preset slow -b:v "${VB}k" \
  -pass 1 -passlogfile "$TMP/pass" -an -f null /dev/null
ffmpeg -nostdin -y -loglevel error -i "$IN" -vf "$VF" -c:v libx264 -preset slow -b:v "${VB}k" \
  -maxrate "$((VB*2))k" -bufsize "$((VB*2))k" -pass 2 -passlogfile "$TMP/pass" \
  -c:a aac -b:a 96k -movflags +faststart "$TMP/out.mp4"
mv "$TMP/out.mp4" "$OUT"

SIZE=$(($(wc -c < "$OUT")))
echo "NEN_XONG $OUT: ${DUR}s, video ${VB}k, $SIZE byte"
[ "$SIZE" -lt 9800000 ] || { echo "Vượt 10 MB: chạy lại với MB đích nhỏ hơn"; exit 2; }
