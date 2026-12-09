// typescript ~5.9 / src/portal-v2/features/chu/KhoiQuangCao.tsx / Khối "Quảng cáo" ở trang Cần duyệt và thẻ "Quảng cáo hôm nay" ở trang chính
import { useCallback, useEffect, useRef, useState } from 'react';

import {
  doiHanhDong,
  fetchQcChoDuyet,
  fetchQcTongQuan,
  guiHanhDongQc,
  nhanTien,
  QC_HOAN_TAC_MS,
  type QcDaLam,
  type QcDeNghi,
  type QcTongQuan,
  soNhoTuO,
} from './quangCaoLogic.js';
import { useHoiDinhKy } from './useMotChoDuyet.js';

const NHIP_QC_MS = 15_000;

export interface KhoiQuangCaoViewProps {
  deNghi: readonly QcDeNghi[];
  daLam: readonly QcDaLam[];
  loi: string;
  dangGui: boolean;
  onHanhDong: (de: QcDeNghi, loai: 'dong_y' | 'bo' | 'sua', giaTriMoi?: number) => void;
  onHoanTac: (da: QcDaLam) => void;
}

const LOI_SO = 'Anh/chị gõ số tiền lớn hơn 0 giúp em, ví dụ 360.000 hoặc 12,50.';

const NHAN_DA_LAM: Record<QcDaLam['loai'], string> = {
  dong_y: 'Em đã ghi nhận anh/chị duyệt',
  bo: 'Em đã bỏ đề nghị',
  sua: 'Em đã ghi nhận số mới của anh/chị',
};

function TheDeNghi({
  de,
  dangGui,
  onHanhDong,
}: {
  de: QcDeNghi;
  dangGui: boolean;
  onHanhDong: KhoiQuangCaoViewProps['onHanhDong'];
}) {
  const [dangSua, setDangSua] = useState(false);
  const [so, setSo] = useState('');
  const [loiSo, setLoiSo] = useState('');
  const nut = 'min-h-12 rounded-xl border px-4 text-[16px] font-semibold disabled:opacity-50';
  return (
    <li data-testid="qc-the" className="space-y-2 rounded-xl border bg-card px-4 py-3">
      <p className="text-[16px]">{de.cau}</p>
      {dangSua ? (
        <div className="space-y-2">
          <label className="block text-[16px]">
            {`Số mới (${nhanTien(de.tien_te)})`}
            <input
              inputMode="numeric"
              value={so}
              onChange={(e) => setSo(e.target.value)}
              className="mt-1 min-h-12 w-full rounded-xl border bg-background px-3 text-[16px]"
            />
          </label>
          {loiSo ? (
            <p className="text-[16px] text-destructive" role="alert">
              {loiSo}
            </p>
          ) : null}
          <div className="flex gap-2">
            <button
              type="button"
              disabled={dangGui}
              className={`${nut} bg-primary text-primary-foreground`}
              onClick={() => {
                const n = soNhoTuO(so, de.so_mu ?? 0);
                if (n === null) {
                  setLoiSo(LOI_SO);
                  return;
                }
                setLoiSo('');
                onHanhDong(de, 'sua', n);
              }}
            >
              Lưu số mới
            </button>
            <button type="button" className={nut} onClick={() => setDangSua(false)}>
              Thôi
            </button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={dangGui}
            className={`${nut} bg-primary text-primary-foreground`}
            onClick={() => onHanhDong(de, 'dong_y')}
          >
            Duyệt
          </button>
          <button type="button" disabled={dangGui} className={nut} onClick={() => onHanhDong(de, 'bo')}>
            Bỏ
          </button>
          <button type="button" disabled={dangGui} className={nut} onClick={() => setDangSua(true)}>
            Sửa số
          </button>
        </div>
      )}
    </li>
  );
}

export function KhoiQuangCaoView({ deNghi, daLam, loi, dangGui, onHanhDong, onHoanTac }: KhoiQuangCaoViewProps) {
  if (deNghi.length === 0 && daLam.length === 0 && !loi) return null;
  return (
    <section
      data-testid="khoi-quang-cao"
      className="space-y-2 rounded-xl border-2 border-amber-500/60 bg-amber-500/10 px-4 py-3"
    >
      <h2 className="text-[16px] font-semibold">{`Quảng cáo: ${deNghi.length} đề nghị chờ anh/chị`}</h2>
      {loi ? (
        <p className="text-[16px] text-destructive" role="alert">
          {loi}
        </p>
      ) : null}
      <ul className="space-y-2">
        {daLam.map((da) => (
          <li
            key={`da-${da.ma}`}
            data-testid="qc-hoan-tac"
            className="flex flex-wrap items-center justify-between gap-2 rounded-xl border bg-card px-4 py-3"
          >
            <span className="text-[16px]">{`${NHAN_DA_LAM[da.loai]}: ${da.cau}`}</span>
            <button
              type="button"
              disabled={dangGui}
              className="min-h-12 rounded-xl border px-4 text-[16px] font-semibold"
              onClick={() => onHoanTac(da)}
            >
              Hoàn tác
            </button>
          </li>
        ))}
        {deNghi.map((de) => (
          <TheDeNghi key={de.ma} de={de} dangGui={dangGui} onHanhDong={onHanhDong} />
        ))}
      </ul>
    </section>
  );
}

/** Khối có trạng thái: hỏi máy chủ mỗi 15 giây (nhịp chung), gửi hành động, giữ Hoàn tác 10 giây. */
export function KhoiQuangCao() {
  const tai = useHoiDinhKy(fetchQcChoDuyet, NHIP_QC_MS);
  const [daLam, setDaLam] = useState<QcDaLam[]>([]);
  const [an, setAn] = useState<ReadonlySet<string>>(new Set());
  const [loi, setLoi] = useState('');
  const [dangGui, setDangGui] = useState(false);
  const hen = useRef<Set<ReturnType<typeof setTimeout>>>(new Set());

  useEffect(() => {
    const dangHen = hen.current;
    return () => {
      for (const t of dangHen) clearTimeout(t);
    };
  }, []);

  const henHetHan = useCallback((da: QcDaLam) => {
    const t = setTimeout(() => {
      hen.current.delete(t);
      setDaLam((ds) => ds.filter((d) => d.ma !== da.ma));
    }, QC_HOAN_TAC_MS);
    hen.current.add(t);
  }, []);

  const onHanhDong: KhoiQuangCaoViewProps['onHanhDong'] = async (de, loai, giaTriMoi) => {
    setDangGui(true);
    setLoi('');
    const kq = await guiHanhDongQc(de.ma, {
      hanh_dong: loai,
      ma_bam: de.ma_bam,
      ...(giaTriMoi !== undefined ? { gia_tri_moi: giaTriMoi } : {}),
    });
    setDangGui(false);
    if (!kq.ok) {
      setLoi(kq.loi ?? '');
      return;
    }
    const da = doiHanhDong(de, loai, kq, Date.now());
    setAn((s) => new Set(s).add(de.ma));
    setDaLam((ds) => [...ds, da]);
    henHetHan(da);
  };

  const onHoanTac = async (da: QcDaLam) => {
    setDangGui(true);
    setLoi('');
    const kq = await guiHanhDongQc(da.ma, { hanh_dong: 'hoan_tac', ma_bam: da.ma_bam });
    setDangGui(false);
    if (!kq.ok) {
      setLoi(kq.loi ?? '');
      return;
    }
    setDaLam((ds) => ds.filter((d) => d.ma !== da.ma));
    setAn((s) => {
      const moi = new Set(s);
      moi.delete(da.ma_goc);
      moi.delete(da.ma);
      return moi;
    });
  };

  const conLai = (tai?.de_nghi ?? []).filter((d) => !an.has(d.ma));
  return (
    <KhoiQuangCaoView
      deNghi={conLai}
      daLam={daLam}
      loi={loi}
      dangGui={dangGui}
      onHanhDong={(de, loai, so) => void onHanhDong(de, loai, so)}
      onHoanTac={(da) => void onHoanTac(da)}
    />
  );
}

/** Thẻ trên trang chính: chi hôm nay so với trần, việc em tự làm, đề nghị đang chờ. Công ty chưa dùng quảng cáo thì không hiện. */
export function TheQuangCaoHomNay({ tongQuan }: { tongQuan: QcTongQuan | null }) {
  if (!tongQuan || (tongQuan.tien_te.length === 0 && tongQuan.nhan_su.length === 0)) return null;
  return (
    <section data-testid="the-quang-cao-hom-nay" className="space-y-1 rounded-xl border bg-card px-4 py-3">
      <h2 className="text-[17px] font-semibold">Quảng cáo hôm nay</h2>
      {tongQuan.tien_te.map((t) => (
        <p key={t.tien_te} className="text-[16px]">
          {t.tran_viet
            ? `Em đã chi ${t.chi_hom_nay_viet}, anh/chị cho tối đa ${t.tran_viet} mỗi ngày`
            : `Em đã chi ${t.chi_hom_nay_viet}`}
        </p>
      ))}
      <p className="text-[16px]">{`Em tự làm ${tongQuan.so_viec_tu_lam_hom_nay} việc trong phạm vi anh/chị cho phép`}</p>
      {tongQuan.so_cho_duyet > 0 ? (
        <p className="text-[16px] font-semibold">{`${tongQuan.so_cho_duyet} đề nghị đang chờ anh/chị duyệt`}</p>
      ) : null}
    </section>
  );
}

/** Thẻ có trạng thái cho ChuHomePage: hỏi cùng nhịp 15 giây. */
export function TheQuangCaoHomNayTuDong() {
  const tq = useHoiDinhKy(fetchQcTongQuan, NHIP_QC_MS);
  return <TheQuangCaoHomNay tongQuan={tq} />;
}
