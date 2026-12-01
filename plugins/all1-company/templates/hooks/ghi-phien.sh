#!/bin/sh
# Ghi sổ phiên tự động cho công ty AI (gói all1-company, từ bản 0.10.0; cập nhật 0.13.0).
# Claude Code gọi script này qua hook trong .claude/settings.json.
# Mỗi nhân sự là một đoạn chat; mỗi đoạn chat sinh tác vụ (agent con) cho việc của chính vai mình.
# Mỗi sự kiện ghi một dòng JSON vào brain/nhat-ky/phien-tu-dong.jsonl:
#   SessionStart      đoạn chat nào mở, lúc nào; phiên mới chưa có tên thì đặt tên "CEO"
#   UserPromptSubmit  khi gõ /nhan-vai <tên>: đoạn chat nào nhận vai nào; đặt tên đoạn chat.
#                     Mọi lượt nhắn: in "Giờ hiện tại" vào ngữ cảnh (không ghi vào file)
#   PreToolUse Agent  đoạn chat nào sinh tác vụ của vai nào, cho phiếu nào
#   SubagentStop      tác vụ nào xong, mã tác vụ, file nhật ký của tác vụ
# Mã phiếu: YYMMDD-NN (phiếu phòng, phiếu lẻ) hoặc YYMMDD-NN<chữ> (phiếu con), ví dụ 261130-09a.
# Không ghi nội dung tin nhắn hay câu trả lời, chỉ ghi mã phiếu tìm thấy trong đó.
# Script không bao giờ chặn việc: mọi lỗi đều bỏ qua, luôn thoát 0.

D="${CLAUDE_PROJECT_DIR:-.}"
F="$D/brain/nhat-ky/phien-tu-dong.jsonl"
J=$(tr -d '\r\n')

lay() {
  printf '%s' "$J" | sed -nE 's/.*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -n 1
}

ma_phieu() {
  printf '%s' "$1" | grep -oE '(^|[^0-9])[0-9]{6}-[0-9]{2}[a-z]?([^0-9a-z]|$)' | head -n 1 | grep -oE '[0-9]{6}-[0-9]{2}[a-z]?'
}

ghi() {
  mkdir -p "$D/brain/nhat-ky" 2>/dev/null
  printf '{"luc":"%s","su_kien":"%s","phien":"%s"%s}\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$ev" "$sid" "$1" >> "$F" 2>/dev/null
}

gio=$(date '+%Y-%m-%d %H:%M')
ev=$(lay hook_event_name)
sid=$(lay session_id)

case "$ev" in
  SessionStart)
    nguon=$(lay source)
    ten=$(lay session_title)
    ghi ",\"nguon\":\"$nguon\",\"ten_phien\":\"$ten\",\"model\":\"$(lay model)\""
    if [ "$nguon" = "startup" ] && [ -z "$ten" ]; then
      # Phiên mới chưa có tên: đặt tên "CEO". /nhan-vai sẽ đổi thành tên của vai.
      printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","sessionTitle":"CEO","additionalContext":"Mã phiên này: %s. Tên phiên: CEO. Giờ hiện tại: %s. Sổ phiên: brain/doi-ngu/so-phien.md."}}\n' "$sid" "$gio"
    else
      printf 'Mã phiên này: %s. Giờ hiện tại: %s. Sổ phiên: brain/doi-ngu/so-phien.md.\n' "$sid" "$gio"
    fi
    ;;
  UserPromptSubmit)
    p=$(lay prompt)
    case "$p" in
      /nhan-vai*)
        vai=$(printf '%s' "$p" | sed -E 's#^/nhan-vai[[:space:]]*##; s#(\\[nrt]|[[:space:]])+$##')
        ghi ",\"nhan_vai\":\"$vai\",\"ten_phien\":\"$(lay session_title)\""
        if [ -n "$vai" ]; then
          printf '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","sessionTitle":"%s","additionalContext":"Mã phiên này: %s. Tên phiên đã đặt: %s. Giờ hiện tại: %s."}}\n' "$vai" "$sid" "$vai" "$gio"
        else
          printf 'Mã phiên này: %s. Giờ hiện tại: %s.\n' "$sid" "$gio"
        fi
        ;;
      *)
        # Mọi lượt nhắn khác: báo giờ để nhân sự ghi nhật ký phiếu đúng giờ.
        printf 'Giờ hiện tại: %s.\n' "$gio"
        ;;
    esac
    ;;
  PreToolUse)
    ghi ",\"sinh_tac_vu\":\"$(lay subagent_type)\",\"ma_phieu\":\"$(ma_phieu "$(lay prompt)")\""
    ;;
  SubagentStop)
    ghi ",\"tac_vu\":\"$(lay agent_type)\",\"agent_id\":\"$(lay agent_id)\",\"ma_phieu\":\"$(ma_phieu "$(lay last_assistant_message)")\",\"nhat_ky_tac_vu\":\"$(lay agent_transcript_path)\""
    ;;
esac
exit 0
