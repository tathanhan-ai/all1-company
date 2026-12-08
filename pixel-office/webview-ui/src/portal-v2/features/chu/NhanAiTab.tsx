// typescript ~5.9 / src/portal-v2/features/chu/NhanAiTab.tsx / Thẻ Nhắn AI: gửi ảnh và trò chuyện bằng lời thường
import { CeoChatPanel } from '@v2/components/ceo-chat/CeoChatPanel.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import { ImagePlus } from 'lucide-react';
import { useRef, useState } from 'react';

import { guiAnh, kiemAnh } from './anhChu.js';

export interface NhanAiTabProps {
  ctx: PortalV2Context;
  /** Ô nhắn điền sẵn, ví dụ khi chủ bấm "Sửa" một bài. */
  prefill?: string;
}

export function NhanAiTab({ ctx, prefill }: NhanAiTabProps) {
  const chonTep = useRef<HTMLInputElement>(null);
  const [dangGui, setDangGui] = useState(false);
  const [thongBao, setThongBao] = useState<{ ok: boolean; chu: string } | null>(null);
  // Chủ chọn ảnh từ gợi ý dưới khung chat thì báo ở đó, không báo trên đầu thẻ (khuất màn hình).
  const [tuGoiY, setTuGoiY] = useState(false);

  const moChonAnh = (goiY: boolean) => {
    setTuGoiY(goiY);
    chonTep.current?.click();
  };

  const gui = async (tep: File[]) => {
    const loi = kiemAnh(tep);
    if (loi) {
      setThongBao({ ok: false, chu: loi });
      return;
    }
    setDangGui(true);
    setThongBao(null);
    try {
      const res = await guiAnh(tep);
      const chiTiet = typeof res.data.detail === 'string' ? res.data.detail : '';
      setThongBao(
        res.ok
          ? { ok: true, chu: `Em đã nhận ${tep.length} ảnh.` }
          : { ok: false, chu: chiTiet || 'Chưa gửi được ảnh, anh/chị chọn lại giúp em.' },
      );
    } catch {
      setThongBao({ ok: false, chu: 'Chưa đọc được ảnh, anh/chị chọn lại giúp em.' });
    } finally {
      setDangGui(false);
    }
  };

  return (
    <section className="space-y-3" data-testid="chu-the-nhan-ai">
      <input
        ref={chonTep}
        type="file"
        accept="image/*"
        multiple
        className="hidden"
        onChange={(e) => {
          const tep = Array.from(e.target.files ?? []);
          e.target.value = '';
          if (tep.length > 0) void gui(tep);
        }}
      />
      <button
        type="button"
        disabled={dangGui}
        onClick={() => moChonAnh(false)}
        className="flex min-h-14 w-full items-center justify-center gap-2 rounded-xl border-2 border-primary bg-card px-4 font-semibold disabled:opacity-50"
      >
        <ImagePlus className="size-6" aria-hidden="true" />
        <span>{dangGui ? 'Đang gửi ảnh…' : 'Chọn ảnh để gửi cho em'}</span>
      </button>
      {thongBao && !tuGoiY ? (
        <p
          role={thongBao.ok ? 'status' : 'alert'}
          className={thongBao.ok ? 'font-semibold' : 'font-semibold text-destructive'}
        >
          {thongBao.chu}
        </p>
      ) : null}
      <CeoChatPanel
        chiTinNguoi
        prefill={prefill}
        onGuiAnh={() => moChonAnh(true)}
        dangGuiAnh={dangGui}
        thongBaoAnh={tuGoiY ? thongBao : null}
        onOpenApprovals={() => ctx.onNavigateSection('approvals')}
      />
    </section>
  );
}
