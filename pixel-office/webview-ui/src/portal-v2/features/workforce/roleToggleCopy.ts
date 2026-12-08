// What the owner reads before a role joins or leaves the team. Changing the team is a red-lane change
// (LUAT-CHUNG §8, `modify_rules_agents_skills`), and a stray tap on a switch once turned a role on unnoticed.

export interface RoleToggleCopy {
  title: string;
  body: string;
  confirm: string;
}

/** For the pixel-art drawer and the old CRM, which have no dialog component: the browser's own confirm box. */
export function confirmRoleToggle(name: string, nextActive: boolean): boolean {
  if (typeof window === 'undefined' || typeof window.confirm !== 'function') return true;
  const copy = roleToggleCopy(name, nextActive);
  return window.confirm(`${copy.title}\n\n${copy.body}`);
}

export function roleToggleCopy(name: string, nextActive: boolean): RoleToggleCopy {
  if (nextActive) {
    return {
      title: `Bật vai ${name}?`,
      body:
        'Vai này vào đội hình: ops/bots.md, sơ đồ và văn phòng 2D/3D cập nhật ngay. Đổi đội hình là việc Làn Đỏ. ' +
        'Sau khi bật, vào đoạn chat CEO trên Claude Desktop bấm "Mở đội ngay" để mở đoạn chat cho vai.',
      confirm: 'Bật vai',
    };
  }
  return {
    title: `Tắt vai ${name}?`,
    body:
      'Vai này rời đội hình và không nhận phiếu mới. Đoạn chat cũ của vai không bị xoá; lưu trữ nó trên Claude Desktop nếu không dùng nữa.',
    confirm: 'Tắt vai',
  };
}
