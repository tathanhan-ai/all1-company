// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/components/issue-properties/IssueProperties.tsx@e77fbbee
// typescript ~5.9 / src/portal-v2/features/properties/IssueProperties.tsx / Cột Thuộc tính của một phiếu: đổi tại chỗ, nút duyệt, nút Chrome
import {
  type DuAn,
  loiGhi,
  type MucTieu,
  type PhieuDto,
  suaPhieu,
  type SuaPhieuBody,
  type TrangThai,
  type UuTien,
} from '@v2/api/phieuApi.js';
import { extractSeatUid, normalizeNfc, postJson } from '@v2/api/portalApi.js';
import { lamMoiV6 } from '@v2/api/useV6.js';
import { PriorityIcon } from '@v2/components/phieu/PriorityIcon.js';
import { StatusIcon } from '@v2/components/phieu/StatusIcon.js';
import { Button } from '@v2/components/ui/button.js';
import { Input } from '@v2/components/ui/input.js';
import { Select, SelectContent, SelectItem, SelectTrigger } from '@v2/components/ui/select.js';
import { hienHan, ngayGioVn } from '@v2/features/phieu/locPhieu.js';
import { dichChuChon } from '@v2/features/phieu/trangThai.js';
import { Globe } from 'lucide-react';
import { type ReactNode, useState } from 'react';

import type { RosterRoleItem } from '../../../vn/vnOfficeDrawerHelpers.js';
import { type IssueMeta, issueThreadKey, sendChatMessage, sendErrorText } from '../chat/chatApi.js';
import { GoiYTuanNay } from '../chu/GoiYTuanNay.js';
import { usePhieuCoBai } from '../chu/useMotChoDuyet.js';
import { NutPhanQuyet } from './NutPhanQuyet.js';

const KHONG = '__khong__';

function Row({ label, testId, children }: { label: string; testId?: string; children: ReactNode }) {
  return (
    <div data-testid={testId} className="flex items-start justify-between gap-3 py-2 text-sm">
      <dt className="shrink-0 text-muted-foreground">{label}</dt>
      <dd className="min-w-0 text-right text-foreground">{children}</dd>
    </div>
  );
}

interface LuaChon {
  value: string;
  label: string;
}

/** Ô chọn một giá trị: chữ hiện nằm ngoài danh sách thả (để vẽ tĩnh cũng thấy). */
function ChonMot({
  hienThi,
  value,
  luaChon,
  nhan,
  onChange,
}: {
  hienThi: string;
  value: string;
  luaChon: readonly LuaChon[];
  nhan: string;
  onChange: (v: string) => void;
}) {
  return (
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger
        size="sm"
        aria-label={nhan}
        className="h-7 max-w-full border-transparent bg-transparent px-1.5 text-sm shadow-none hover:bg-accent/50"
      >
        <span className="truncate">{hienThi}</span>
      </SelectTrigger>
      <SelectContent>
        {luaChon.map((l) => (
          <SelectItem key={l.value} value={l.value}>
            {l.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

export interface IssuePropertiesProps {
  ma: string;
  phieu: PhieuDto | null;
  issue?: IssueMeta | null;
  roster: readonly RosterRoleItem[];
  duAn: readonly DuAn[];
  mucTieu: readonly MucTieu[];
  desktopOnline: boolean;
  role?: RosterRoleItem;
  /** Mã phiếu → mã bài của lô tuần (phiếu có bài đăng). */
  phieuCoBai?: ReadonlyMap<string, string>;
  onOpenTuanNay?: () => void;
  onJumpToAgentDesk: (roleSlug: string, seatUid?: string) => void;
  onOpenAgent: (roleSlug: string) => void;
  onOpenIssue: (ma: string) => void;
  onDone: () => void;
}

export function IssueProperties({
  ma,
  phieu,
  issue,
  roster,
  duAn,
  mucTieu,
  desktopOnline,
  role,
  phieuCoBai,
  onOpenTuanNay,
  onJumpToAgentDesk,
  onOpenAgent,
  onOpenIssue,
  onDone,
}: IssuePropertiesProps) {
  const [evidence, setEvidence] = useState(phieu?.link_van_hanh ?? issue?.ops_evidence_url ?? '');
  const [loiThuocTinh, setLoiThuocTinh] = useState('');
  const [loiHanhDong, setLoiHanhDong] = useState('');
  const [busy, setBusy] = useState(false);

  if (!phieu) {
    return (
      <div data-testid="issue-properties" className="p-3 text-sm text-muted-foreground">
        Đang tải…
      </div>
    );
  }

  const hasPosts = phieuCoBai?.has(ma) ?? false;
  const awaitingOps = phieu.trang_thai_goc === 'awaiting_ops';
  const assignee = phieu.nguoi_nhan;
  const tenVai = (slug: string): string => roster.find((r) => r.slug === slug)?.display_name ?? slug;

  const ghi = async (than: SuaPhieuBody) => {
    setLoiThuocTinh('');
    const res = await suaPhieu(ma, than);
    if (!res.ok) {
      setLoiThuocTinh(loiGhi(res.status, res.data.detail, 'Không đổi được, thử lại.'));
      return;
    }
    lamMoiV6();
    onDone();
  };

  const handoffChrome = async () => {
    setBusy(true);
    setLoiHanhDong('');
    try {
      const res = await sendChatMessage(issueThreadKey(ma), {
        content: `/dang-da-kenh-tu-dong ${ma}`,
        lane: 'desktop_chrome',
      });
      if (!res.ok) setLoiHanhDong(sendErrorText(res.status, res.detail));
      else onDone();
    } finally {
      setBusy(false);
    }
  };

  const submitEvidence = async () => {
    if (!evidence.trim()) {
      setLoiHanhDong('Dán link nghiệm thu trước khi gửi.');
      return;
    }
    setBusy(true);
    setLoiHanhDong('');
    try {
      const res = await postJson<{ detail?: string }>(
        `/api/v4/tasks/${encodeURIComponent(ma)}/complete-ops`,
        { evidence_url: evidence.trim(), operator_note: normalizeNfc('Đã nghiệm thu link thật') },
      );
      if (!res.ok) {
        setLoiHanhDong(loiGhi(res.status, res.data.detail, 'Không gửi được link nghiệm thu.'));
        return;
      }
      onDone();
    } finally {
      setBusy(false);
    }
  };

  const vaiBat = roster.filter((r) => r.active);
  const tenDuAn = duAn.find((d) => d.id === phieu.du_an_id)?.ten ?? (phieu.du_an_id === null ? 'Không dự án' : `Dự án ${phieu.du_an_id}`);
  const tenMucTieu =
    mucTieu.find((m) => m.id === phieu.muc_tieu_id)?.ten ?? (phieu.muc_tieu_id === null ? 'Không mục tiêu' : `Mục tiêu ${phieu.muc_tieu_id}`);
  const dongPhu = phieu.buoc_con ?? (phieu.bi_tra_ve ? 'Bị trả về' : null);
  const chuaCo = (v: string | null | undefined): string => (v && v.trim() ? v : 'Chưa có');

  return (
    <div data-testid="issue-properties" className="space-y-3 p-3">
      <dl className="divide-y">
        <Row label="Trạng thái" testId="issue-prop-trang-thai">
          <div className="flex flex-col items-end">
            <StatusIcon
              trangThai={phieu.trang_thai}
              hienChu
              choPhep={dichChuChon(phieu.trang_thai)}
              onChange={(t: TrangThai) => void ghi({ trang_thai: t })}
            />
            {dongPhu ? <span className="text-xs text-muted-foreground">{dongPhu}</span> : null}
          </div>
        </Row>
        <Row label="Ưu tiên" testId="issue-prop-uu-tien">
          <PriorityIcon uuTien={phieu.uu_tien} hienChu onChange={(u: UuTien) => void ghi({ uu_tien: u })} />
        </Row>
        <Row label="Người nhận">
          <span className="inline-flex items-center justify-end gap-1">
            {assignee ? (
              <button
                type="button"
                data-testid="issue-assignee-link"
                className="text-primary underline-offset-2 hover:underline"
                onClick={() => onOpenAgent(assignee)}
              >
                {phieu.ten_nguoi_nhan || tenVai(assignee)}
              </button>
            ) : (
              <span>Chưa giao</span>
            )}
            <Select value={assignee || KHONG} onValueChange={(v) => void ghi({ nguoi_nhan: v })}>
              <SelectTrigger
                size="sm"
                aria-label="Đổi người nhận"
                data-testid="issue-prop-nguoi-nhan"
                className="h-6 border-transparent bg-transparent px-1 text-xs text-muted-foreground shadow-none"
              >
                <span>Đổi</span>
              </SelectTrigger>
              <SelectContent>
                {vaiBat.map((r) => (
                  <SelectItem key={r.slug} value={r.slug}>
                    {r.display_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </span>
        </Row>
        <Row label="Người chấm">{phieu.nguoi_cham ? phieu.ten_nguoi_cham || tenVai(phieu.nguoi_cham) : 'Chưa có'}</Row>
        <Row label="Dự án" testId="issue-prop-du-an">
          <ChonMot
            hienThi={tenDuAn}
            value={phieu.du_an_id === null ? KHONG : String(phieu.du_an_id)}
            nhan="Đổi dự án"
            luaChon={[{ value: KHONG, label: 'Không dự án' }, ...duAn.map((d) => ({ value: String(d.id), label: d.ten }))]}
            onChange={(v) => void ghi({ du_an_id: v === KHONG ? null : Number(v) })}
          />
        </Row>
        <Row label="Mục tiêu" testId="issue-prop-muc-tieu">
          <ChonMot
            hienThi={tenMucTieu}
            value={phieu.muc_tieu_id === null ? KHONG : String(phieu.muc_tieu_id)}
            nhan="Đổi mục tiêu"
            luaChon={[
              { value: KHONG, label: 'Không mục tiêu' },
              ...mucTieu.map((m) => ({ value: String(m.id), label: m.ten })),
            ]}
            onChange={(v) => void ghi({ muc_tieu_id: v === KHONG ? null : Number(v) })}
          />
        </Row>
        <Row label="Phiếu cha">
          {phieu.phieu_cha ? (
            <button
              type="button"
              data-testid="issue-prop-phieu-cha"
              className="font-mono text-xs text-primary underline-offset-2 hover:underline"
              onClick={() => onOpenIssue(phieu.phieu_cha as string)}
            >
              {phieu.phieu_cha}
            </button>
          ) : (
            'Chưa có'
          )}
        </Row>
        <Row label="Chặn bởi">
          {phieu.chan_boi ? (
            <button
              type="button"
              data-testid="issue-prop-chan-boi"
              className="font-mono text-xs text-primary underline-offset-2 hover:underline"
              onClick={() => onOpenIssue(phieu.chan_boi as string)}
            >
              {phieu.chan_boi}
            </button>
          ) : (
            'Chưa có'
          )}
        </Row>
        <Row label="Loại việc">{chuaCo(phieu.loai_viec)}</Row>
        <Row label="Cần chủ duyệt">{phieu.lan_do ? 'Có' : 'Không'}</Row>
        {phieu.decision_id ? (
          <Row label="Mã quyết định">
            <span data-testid="issue-decision-id" className="font-mono text-xs">
              {phieu.decision_id}
            </span>
          </Row>
        ) : null}
        <Row label="Hạn">{hienHan(phieu.han)}</Row>
        <Row label="Ngân sách">{`${phieu.ngan_sach.toLocaleString('vi-VN')} ₫`}</Row>
        <Row label="Điểm">
          {`Tự chấm ${phieu.diem_tu_cham ?? '–'} · Chấm chéo ${phieu.diem_cham_cheo ?? '–'}/10 · Vòng ${phieu.vong_cham}`}
        </Row>
        <Row label="Người tạo">{phieu.nguoi_tao === 'chu' ? 'Chủ' : tenVai(phieu.nguoi_tao)}</Row>
        <Row label="Tạo lúc">{ngayGioVn(phieu.tao_luc)}</Row>
        <Row label="Bắt đầu">{ngayGioVn(phieu.bat_dau_luc)}</Row>
        <Row label="Xong">{ngayGioVn(phieu.xong_luc)}</Row>
        <Row label="Cập nhật">{ngayGioVn(phieu.cap_nhat_luc)}</Row>
      </dl>

      {loiThuocTinh ? (
        <p data-testid="issue-prop-error" className="text-xs text-red-400" role="alert">
          {loiThuocTinh}
        </p>
      ) : null}

      {hasPosts && onOpenTuanNay ? (
        <GoiYTuanNay testId="issue-goi-y-tuan-nay" onMo={onOpenTuanNay} />
      ) : hasPosts ? (
        <p data-testid="issue-goi-y-tuan-nay" className="text-xs text-muted-foreground">
          Có bài đăng: xem ở trang Tuần này
        </p>
      ) : null}

      <NutPhanQuyet ma={ma} trangThaiGoc={phieu.trang_thai_goc} tienTo="issue" onDone={onDone} />

      <div className="space-y-1.5">
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="w-full"
          data-testid="issue-action-chrome"
          disabled={busy}
          onClick={() => void handoffChrome()}
        >
          <Globe className="size-3.5" aria-hidden />
          Giao Claude Desktop đăng qua Chrome
        </Button>
        <p data-testid="issue-desktop-status" className="text-xs text-muted-foreground">
          Claude Desktop: {desktopOnline ? 'Đang mở' : 'Chờ bật'}
        </p>
        {hasPosts && onOpenTuanNay ? (
          <GoiYTuanNay testId="issue-goi-y-tuan-nay-chrome" onMo={onOpenTuanNay} />
        ) : null}
      </div>

      <div className="space-y-1.5">
        <p data-testid="issue-action-evidence" className="text-sm text-muted-foreground">
          Dán link nghiệm thu
        </p>
        <Input
          data-testid="issue-evidence-url"
          value={evidence}
          disabled={!awaitingOps}
          onChange={(e) => {
            setEvidence(e.target.value);
            setLoiHanhDong('');
          }}
          placeholder="https://…"
        />
        {awaitingOps ? (
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="w-full"
            data-testid="issue-evidence-submit"
            disabled={busy}
            onClick={() => void submitEvidence()}
          >
            Gửi nghiệm thu
          </Button>
        ) : (
          <p className="text-xs text-muted-foreground">Phiếu chưa ở bước chờ nghiệm thu.</p>
        )}
      </div>

      {loiHanhDong ? (
        <p data-testid="issue-chrome-error" className="text-xs text-red-400" role="alert">
          {loiHanhDong}
        </p>
      ) : null}

      <Button
        type="button"
        variant="outline"
        size="sm"
        className="w-full"
        data-testid="issue-jump-desk-btn"
        disabled={!assignee}
        onClick={() => onJumpToAgentDesk(assignee, extractSeatUid(role?.visual_profile))}
      >
        Xem bàn làm việc 2D/3D ↗
      </Button>
    </div>
  );
}

/** Bản nối dữ liệu thật: gác lô tuần để nhận ra phiếu có bài đăng; `phieu` do vỏ tải (một nguồn chung với cột giữa). */
export function IssuePropertiesLive(props: Omit<IssuePropertiesProps, 'phieuCoBai'>) {
  const phieuCoBai = usePhieuCoBai();
  return <IssueProperties {...props} phieuCoBai={phieuCoBai} />;
}
