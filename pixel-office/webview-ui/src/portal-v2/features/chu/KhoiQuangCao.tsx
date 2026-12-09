// typescript ~5.9 / src/portal-v2/features/chu/KhoiQuangCao.tsx / Khối "Quảng cáo" ở trang Cần duyệt và thẻ "Quảng cáo hôm nay" ở trang chính
import { useEffect, useRef, useState } from 'react';

import {
  batDauGui,
  CAU_DA_BO,
  coTheHoanTac,
  fetchQcChoDuyet,
  fetchQcTongQuan,
  hetHan,
  mocHetHanKe,
  nhanTien,
  QC_TRANG_THAI_DAU,
  type QcDaLam,
  type QcDeNghi,
  type QcTongQuan,
  type QcTrangThai,
  soNhoTuO,
  taoMayGui,
  xongHanhDong,
  xongHoanTac,
} from './quangCaoLogic.js';
import { useHoiDinhKy, useHoiDinhKyCoTai } from './useMotChoDuyet.js';

const NHIP_QC_MS = 15_000;

export interface KhoiQuangCaoViewProps {
  deNghi: readonly QcDeNghi[];
  daLam: readonly QcDaLam[];
  loi: string;
  dangGui: boolean;
  /** Giờ hiện tại (ms) để biết Hoàn tác còn hạn không (do khối có trạng thái cấp, view không tự lấy giờ). */
  bayGio: number;
  onHanhDong: (de: QcDeNghi, loai: 'dong_y' | 'bo' | 'sua', giaTriMoi?: number) => void;
  onHoanTac: (da: QcDaLam) => void;
}

const LOI_SO = 'Anh/chị gõ số tiền lớn hơn 0 giúp em, ví dụ 360.000 hoặc 12,50.';

const NHAN_DA_LAM: Record<Exclude<QcDaLam['loai'], 'bo'>, string> = {
  dong_y: 'Em đã ghi nhận anh/chị duyệt',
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

export function KhoiQuangCaoView({
  deNghi,
  daLam,
  loi,
  dangGui,
  bayGio,
  onHanhDong,
  onHoanTac,
}: KhoiQuangCaoViewProps) {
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
            <span className="text-[16px]">
              {da.loai === 'bo' ? `${CAU_DA_BO}: ${da.cau}` : `${NHAN_DA_LAM[da.loai]}: ${da.cau}`}
            </span>
            {coTheHoanTac(da, bayGio) ? (
              <button
                type="button"
                disabled={dangGui}
                className="min-h-12 rounded-xl border px-4 text-[16px] font-semibold"
                onClick={() => onHoanTac(da)}
              >
                Hoàn tác
              </button>
            ) : null}
          </li>
        ))}
        {deNghi.map((de) => (
          <TheDeNghi key={de.ma} de={de} dangGui={dangGui} onHanhDong={onHanhDong} />
        ))}
      </ul>
    </section>
  );
}

/** Khối có trạng thái: hỏi máy chủ mỗi 15 giây (nhịp chung), tải lại ngay sau mỗi hành động, giữ Hoàn tác 10 giây. */
export function KhoiQuangCao() {
  const { duLieu: tai, taiLai } = useHoiDinhKyCoTai(fetchQcChoDuyet, NHIP_QC_MS);
  const [st, setSt] = useState<QcTrangThai>(QC_TRANG_THAI_DAU);
  const [bayGio, setBayGio] = useState(() => Date.now());
  const may = useRef(taoMayGui());

  // Hẹn đúng một lần render lại ở mốc việc gần nhất hết hạn; hạn tính từ trạng thái, bộ hẹn chỉ đánh thức.
  const moc = mocHetHanKe(st);
  useEffect(() => {
    if (moc === null) return undefined;
    const t = setTimeout(() => {
      const bay = Date.now();
      setBayGio(bay);
      setSt((s) => hetHan(s, bay));
    }, Math.max(0, moc - Date.now()) + 1);
    return () => clearTimeout(t);
  }, [moc]);

  const onHanhDong: KhoiQuangCaoViewProps['onHanhDong'] = async (de, loai, giaTriMoi) => {
    setSt(batDauGui);
    const kq = await may.current.gui(de.ma, {
      hanh_dong: loai,
      ma_bam: de.ma_bam,
      ...(giaTriMoi !== undefined ? { gia_tri_moi: giaTriMoi } : {}),
    });
    if (!kq) return; // bấm lần hai khi lần một chưa xong
    const bay = Date.now();
    setBayGio(bay);
    setSt((s) => xongHanhDong(s, de, loai, kq, bay));
    await taiLai();
  };

  const onHoanTac = async (da: QcDaLam) => {
    setSt(batDauGui);
    const kq = await may.current.gui(da.ma, { hanh_dong: 'hoan_tac', ma_bam: da.ma_bam });
    if (!kq) return;
    setBayGio(Date.now());
    setSt((s) => xongHoanTac(s, da, kq));
    await taiLai();
  };

  const conLai = (tai?.de_nghi ?? []).filter((d) => !st.an.has(d.ma));
  return (
    <KhoiQuangCaoView
      deNghi={conLai}
      daLam={st.daLam}
      loi={st.loi}
      dangGui={st.dangGui}
      bayGio={bayGio}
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
