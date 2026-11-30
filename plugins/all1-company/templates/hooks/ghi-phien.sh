#!/bin/sh
# Ghi sổ phiên tự động cho công ty AI (gói all1-company, từ bản 0.9.0).
# Claude Code gọi script này qua hook trong .claude/settings.json.
# Mỗi sự kiện ghi một dòng JSON vào brain/nhat-ky/phien-tu-dong.jsonl:
#   SessionStart      phiên nào mở, lúc nào, tên phiên nếu đã đặt
#   UserPromptSubmit  chỉ khi chủ gõ /vao-phong: phiên nào là phiên của phòng nào
#   PreToolUse Agent  phiên nào gọi vai nào, cho phiếu nào
#   SubagentStop      vai nào xong, mã agent con, file nhật ký của agent con
# Không ghi nội dung tin nhắn hay câu trả lời, chỉ ghi mã phiếu tìm thấy trong đó.
# Script không bao giờ chặn việc: mọi lỗi đều bỏ qua, luôn thoát 0.

D="${CLAUDE_PROJECT_DIR:-.}"
F="$D/brain/nhat-ky/phien-tu-dong.jsonl"
J=$(tr -d '\r\n')

lay() {
  printf '%s' "$J" | sed -nE 's/.*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -n 1
}

ma_phieu() {
  printf '%s' "$1" | grep -oE '(^|[^0-9])[0-9]{6}-[0-9]{2}([^0-9]|$)' | head -n 1 | grep -oE '[0-9]{6}-[0-9]{2}'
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
    ghi ",\"nguon\":\"$nguon\",\"vai\":\"$(lay agent_type)\",\"ten_phien\":\"$ten\",\"model\":\"$(lay model)\""
    if [ "$nguon" = "startup" ] && [ -z "$ten" ]; then
      # Phiên mới chưa có tên: đặt tên "CEO". /vao-phong sẽ đổi thành "Phòng <tên phòng>".
      printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","sessionTitle":"CEO","additionalContext":"Mã phiên này: %s. Tên phiên: CEO. Sổ phiên: brain/doi-ngu/so-phien.md."}}\n' "$sid"
    else
      printf 'Mã phiên này: %s. Sổ phiên: brain/doi-ngu/so-phien.md.\n' "$sid"
    fi
    ;;
  UserPromptSubmit)
    p=$(lay prompt)
    case "$p" in
      /vao-phong*)
        phong=$(printf '%s' "$p" | sed -E 's#^/vao-phong[[:space:]]*##; s#(\\[nrt]|[[:space:]])+$##')
        ghi ",\"vao_phong\":\"$phong\",\"ten_phien\":\"$(lay session_title)\""
        if [ -n "$phong" ]; then
          printf '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","sessionTitle":"Phòng %s","additionalContext":"Mã phiên này: %s. Tên phiên đã đặt: Phòng %s."}}\n' "$phong" "$sid" "$phong"
        else
          printf 'Mã phiên này: %s.\n' "$sid"
        fi
        ;;
    esac
    ;;
  PreToolUse)
    ghi ",\"goi_vai\":\"$(lay subagent_type)\",\"tu_vai\":\"$(lay agent_type)\",\"ma_phieu\":\"$(ma_phieu "$(lay prompt)")\""
    ;;
  SubagentStop)
    ghi ",\"vai\":\"$(lay agent_type)\",\"agent_id\":\"$(lay agent_id)\",\"ma_phieu\":\"$(ma_phieu "$(lay last_assistant_message)")\",\"nhat_ky_agent\":\"$(lay agent_transcript_path)\""
    ;;
esac
exit 0
