#!/bin/sh
# Ghi sổ phiên tự động cho công ty AI (gói all1-company, từ bản 0.10.0).
# Claude Code gọi script này qua hook trong .claude/settings.json.
# Mỗi nhân sự là một đoạn chat. Mỗi sự kiện ghi một dòng JSON vào brain/nhat-ky/phien-tu-dong.jsonl:
#   SessionStart      đoạn chat nào mở, lúc nào; phiên mới chưa có tên thì đặt tên "CEO"
#   UserPromptSubmit  chỉ khi chủ gõ /nhan-vai <tên>: đoạn chat nào nhận vai nào; đặt tên đoạn chat
#   SubagentStart     có ai tự sinh agent con (trái luật, kiem-tra sẽ báo)
# Không ghi nội dung tin nhắn hay câu trả lời.
# Script không bao giờ chặn việc: mọi lỗi đều bỏ qua, luôn thoát 0.

D="${CLAUDE_PROJECT_DIR:-.}"
F="$D/brain/nhat-ky/phien-tu-dong.jsonl"
J=$(tr -d '\r\n')

lay() {
  printf '%s' "$J" | sed -nE 's/.*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -n 1
}

ghi() {
  mkdir -p "$D/brain/nhat-ky" 2>/dev/null
  printf '{"luc":"%s","su_kien":"%s","phien":"%s"%s}\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$ev" "$sid" "$1" >> "$F" 2>/dev/null
}

ev=$(lay hook_event_name)
sid=$(lay session_id)

case "$ev" in
  SessionStart)
    nguon=$(lay source)
    ten=$(lay session_title)
    ghi ",\"nguon\":\"$nguon\",\"ten_phien\":\"$ten\",\"model\":\"$(lay model)\""
    if [ "$nguon" = "startup" ] && [ -z "$ten" ]; then
      # Phiên mới chưa có tên: đặt tên "CEO". /nhan-vai sẽ đổi thành tên của vai.
      printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","sessionTitle":"CEO","additionalContext":"Mã phiên này: %s. Tên phiên: CEO. Sổ phiên: brain/doi-ngu/so-phien.md."}}\n' "$sid"
    else
      printf 'Mã phiên này: %s. Sổ phiên: brain/doi-ngu/so-phien.md.\n' "$sid"
    fi
    ;;
  UserPromptSubmit)
    p=$(lay prompt)
    case "$p" in
      /nhan-vai*)
        vai=$(printf '%s' "$p" | sed -E 's#^/nhan-vai[[:space:]]*##; s#(\\[nrt]|[[:space:]])+$##')
        ghi ",\"nhan_vai\":\"$vai\",\"ten_phien\":\"$(lay session_title)\""
        if [ -n "$vai" ]; then
          printf '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","sessionTitle":"%s","additionalContext":"Mã phiên này: %s. Tên phiên đã đặt: %s."}}\n' "$vai" "$sid" "$vai"
        else
          printf 'Mã phiên này: %s.\n' "$sid"
        fi
        ;;
    esac
    ;;
  SubagentStart)
    ghi ",\"vi_pham\":\"tu sinh agent con\",\"vai\":\"$(lay agent_type)\""
    ;;
esac
exit 0
