// typescript ~5.9 / src/portal-v2/features/chu/KhoiQuangCao.tsx / Khối "Quảng cáo" ở trang Cần duyệt và thẻ "Quảng cáo hôm nay" ở trang chính
import { type ReactNode, useEffect, useRef, useState } from 'react';

import {
  batDauDieuKhien,
  batDauGui,
  CAU_DA_BO,
  CAU_TAT_HET,
  cauDangDung,
  coTheHoanTac,
  coTheHoanTacTatHet,
  dongHoi,
  fetchQcChoDuyet,
  fetchQcTongQuan,
  goCau,
  gonDungCauTatHet,
  guiDung,
  guiTatHet,
  hetHan,
  hetHanTatHet,
  hoanTacTatHet,
  HOI_DUNG,
  mocHetHanKe,
  mocHetHanTatHet,
  moHoi,
  nhanTien,
  QC_DIEU_KHIEN_DAU,
  QC_TRANG_THAI_DAU,
  type QcDaLam,
  type QcDeNghi,
  type QcDieuKhien,
  type QcDungKhanCap,
  type QcQuangCaoMoi,
  type QcTongQuan,
  type QcTrangThai,
  soNhoTuO,
  taoMayGui,
  xongDung,
  xongHanhDong,
  xongHoanTac,
  xongHoanTacTatHet,
  xongTatHet,
} from './quangCaoLogic.js';
import { useHoiDinhKyCoTai } from './useMotChoDuyet.js';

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

/** Quảng cáo mới: chủ phải thấy đúng hình, lời, người xem và tiền trước khi bấm Duyệt. */
function XemQuangCaoMoi({ qc }: { qc: QcQuangCaoMoi }) {
  const nguon = `/api/v5/phieu/tep?duong=${encodeURIComponent(qc.tep)}`;
  return (
    <div className="space-y-2 text-[16px]">
      <p className="font-semibold">{`Quảng cáo mới: ${qc.ten}`}</p>
      {qc.la_video ? (
        <video src={nguon} controls playsInline preload="metadata" className="max-h-[50dvh] w-full rounded-lg bg-black" />
      ) : (
        <img src={nguon} alt={`Ảnh quảng cáo ${qc.ten}`} className="max-h-[50dvh] w-full rounded-lg object-contain" />
      )}
      <p className="whitespace-pre-wrap">{qc.loi_chinh}</p>
      <p className="font-medium">{qc.tieu_de}</p>
      <ul className="list-disc space-y-0.5 pl-5 text-muted-foreground">
        <li>{`Trang ${qc.trang}, nút Gửi tin nhắn`}</li>
        <li>{`${qc.ngan_sach_viet} mỗi ngày`}</li>
        <li>{`Người xem: ${qc.ai_xem}`}</li>
        <li>Duyệt xong em dựng và để tắt, chưa tốn tiền. Em hỏi anh/chị lần nữa trước khi bật.</li>
      </ul>
    </div>
  );
}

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
      {de.quang_cao_moi ? <XemQuangCaoMoi qc={de.quang_cao_moi} /> : <p className="text-[16px]">{de.cau}</p>}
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
          {de.sua_duoc === false ? null : (
            <button type="button" disabled={dangGui} className={nut} onClick={() => setDangSua(true)}>
              Sửa số
            </button>
          )}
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
export function KhoiQuangCao({
  onXuLy,
  onConHoanTac,
}: {
  /** Chủ vừa xử lý (`true`) hay vừa hoàn tác (`false`) đề nghị mang mã bám này. */
  onXuLy?: (maBam: string, xong: boolean) => void;
  onConHoanTac?: (con: boolean) => void;
} = {}) {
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

  const conHoanTac = st.daLam.length > 0;
  useEffect(() => onConHoanTac?.(conHoanTac), [conHoanTac, onConHoanTac]);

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
    if (kq.ok) onXuLy?.(de.ma_bam, true);
    await taiLai();
  };

  const onHoanTac = async (da: QcDaLam) => {
    setSt(batDauGui);
    const kq = await may.current.gui(da.ma, { hanh_dong: 'hoan_tac', ma_bam: da.ma_bam });
    if (!kq) return;
    setBayGio(Date.now());
    setSt((s) => xongHoanTac(s, da, kq));
    if (kq.ok) onXuLy?.(da.ma_bam, false);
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

export interface DieuKhienQuangCaoViewProps {
  dung: QcDungKhanCap;
  st: QcDieuKhien;
  bayGio: number;
  onHoi: (hoi: 'dung' | 'tat_het') => void;
  onThoi: () => void;
  onGo: (go: string) => void;
  onDung: (bat: boolean) => void;
  onTatHet: () => void;
  onHoanTac: () => void;
}

const CHUA_DUNG: QcDungKhanCap = { bat: false, ly_do: '', luc: null };

/** Nút Dừng AI quảng cáo / Cho chạy lại và Tắt hết quảng cáo. Thuần hiển thị: mọi việc làm qua các hàm được truyền vào. */
export function DieuKhienQuangCaoView({
  dung,
  st,
  bayGio,
  onHoi,
  onThoi,
  onGo,
  onDung,
  onTatHet,
  onHoanTac,
}: DieuKhienQuangCaoViewProps) {
  const nut = 'min-h-12 rounded-xl border px-4 text-[16px] font-semibold disabled:opacity-50';
  return (
    <div data-testid="dieu-khien-quang-cao" className="space-y-2">
      {dung.bat ? (
        <p data-testid="qc-dang-dung" className="text-[16px] font-semibold">
          {cauDangDung(dung)}
        </p>
      ) : null}
      {st.loi ? (
        <p className="text-[16px] text-destructive" role="alert">
          {st.loi}
        </p>
      ) : null}
      {st.bao ? <p className="text-[16px]">{st.bao}</p> : null}
      {coTheHoanTacTatHet(st, bayGio) ? (
        <button type="button" disabled={st.dangGui} className={nut} onClick={onHoanTac}>
          Hoàn tác
        </button>
      ) : null}
      {st.hoi === 'dung' ? (
        <div className="space-y-2">
          <p className="text-[16px]">{HOI_DUNG}</p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={st.dangGui}
              className={`${nut} bg-primary text-primary-foreground`}
              onClick={() => onDung(true)}
            >
              Đồng ý dừng
            </button>
            <button type="button" className={nut} onClick={onThoi}>
              Thôi
            </button>
          </div>
        </div>
      ) : null}
      {st.hoi === 'tat_het' ? (
        <div className="space-y-2">
          <label className="block text-[16px]">
            {`Em sẽ tắt hết quảng cáo em đang quản lý. Anh/chị gõ ${CAU_TAT_HET} để xác nhận`}
            <input
              value={st.go}
              onChange={(e) => onGo(e.target.value)}
              className="mt-1 min-h-12 w-full rounded-xl border bg-background px-3 text-[16px]"
            />
          </label>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={st.dangGui || !gonDungCauTatHet(st.go)}
              className={`${nut} bg-primary text-primary-foreground`}
              onClick={onTatHet}
            >
              Tắt hết quảng cáo
            </button>
            <button type="button" className={nut} onClick={onThoi}>
              Thôi
            </button>
          </div>
        </div>
      ) : null}
      {st.hoi === 'khong' ? (
        <div className="flex flex-wrap gap-2">
          {dung.bat ? (
            <button type="button" disabled={st.dangGui} className={nut} onClick={() => onDung(false)}>
              Cho chạy lại
            </button>
          ) : (
            <button type="button" disabled={st.dangGui} className={nut} onClick={() => onHoi('dung')}>
              Dừng AI quảng cáo
            </button>
          )}
          <button type="button" disabled={st.dangGui} className={nut} onClick={() => onHoi('tat_het')}>
            Tắt hết quảng cáo
          </button>
        </div>
      ) : null}
    </div>
  );
}

/** Điều khiển có trạng thái: gửi có ký qua proxy, tải lại ngay sau mọi kết quả (cả lỗi), giữ Hoàn tác 10 giây. */
export function DieuKhienQuangCao({
  dung,
  taiLai,
}: {
  dung: QcDungKhanCap | undefined;
  taiLai: () => Promise<void>;
}) {
  const [st, setSt] = useState<QcDieuKhien>(QC_DIEU_KHIEN_DAU);
  const [bayGio, setBayGio] = useState(() => Date.now());
  const ban = useRef(false);

  const moc = mocHetHanTatHet(st);
  useEffect(() => {
    if (moc === null) return undefined;
    const t = setTimeout(() => {
      const bay = Date.now();
      setBayGio(bay);
      setSt((s) => hetHanTatHet(s, bay));
    }, Math.max(0, moc - Date.now()) + 1);
    return () => clearTimeout(t);
  }, [moc]);

  const chay = async (lam: () => Promise<void>) => {
    if (ban.current) return; // bấm đúp: chỉ một yêu cầu bay đi
    ban.current = true;
    setSt(batDauDieuKhien);
    try {
      await lam();
    } finally {
      ban.current = false;
      await taiLai();
    }
  };

  const onDung = (bat: boolean) =>
    void chay(async () => {
      const kq = await guiDung(bat);
      setSt((s) => xongDung(s, kq));
    });

  const onTatHet = () =>
    void chay(async () => {
      const kq = await guiTatHet(st.go);
      if (!kq) {
        setSt((s) => ({ ...s, dangGui: false }));
        return;
      }
      const bay = Date.now();
      setBayGio(bay);
      setSt((s) => xongTatHet(s, kq, bay));
    });

  const onHoanTac = () => {
    const tat = st.tatHet;
    if (!tat) return;
    void chay(async () => {
      const { loi } = await hoanTacTatHet(tat);
      setSt((s) => xongHoanTacTatHet(s, loi));
    });
  };

  return (
    <DieuKhienQuangCaoView
      dung={dung ?? CHUA_DUNG}
      st={st}
      bayGio={bayGio}
      onHoi={(hoi) => setSt((s) => moHoi(s, hoi))}
      onThoi={() => setSt(dongHoi)}
      onGo={(go) => setSt((s) => goCau(s, go))}
      onDung={onDung}
      onTatHet={onTatHet}
      onHoanTac={onHoanTac}
    />
  );
}

/** Khối điều khiển trên trang Cần duyệt: hỏi tổng quan cùng nhịp 15 giây; công ty chưa dùng quảng cáo thì không hiện. */
export function DieuKhienQuangCaoTuDong() {
  const { duLieu: tq, taiLai } = useHoiDinhKyCoTai(fetchQcTongQuan, NHIP_QC_MS);
  if (!tq || (tq.tien_te.length === 0 && tq.nhan_su.length === 0 && !tq.dung_khan_cap?.bat)) return null;
  return (
    <section data-testid="khoi-dieu-khien-quang-cao" className="space-y-2 rounded-xl border bg-card px-4 py-3">
      <h2 className="text-[16px] font-semibold">Quảng cáo: dừng hoặc tắt</h2>
      <DieuKhienQuangCao dung={tq.dung_khan_cap} taiLai={taiLai} />
    </section>
  );
}

/** Thẻ trên trang chính: chi hôm nay so với trần, việc em tự làm, đề nghị đang chờ. Công ty chưa dùng quảng cáo thì không hiện. */
export function TheQuangCaoHomNay({
  tongQuan,
  dieuKhien,
  theChoDuyet,
}: {
  tongQuan: QcTongQuan | null;
  /** Nút Dừng và Tắt hết (do thẻ có trạng thái truyền vào; để trống khi chỉ xem). */
  dieuKhien?: ReactNode;
  /** Khối thẻ chờ duyệt (Duyệt, Bỏ, Sửa số) hiện ngay trong thẻ, để chủ duyệt được trên điện thoại. */
  theChoDuyet?: ReactNode;
}) {
  if (
    !tongQuan ||
    (tongQuan.tien_te.length === 0 &&
      tongQuan.nhan_su.length === 0 &&
      !tongQuan.dung_khan_cap?.bat &&
      tongQuan.so_cho_duyet === 0)
  )
    return null;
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
      {tongQuan.so_cho_duyet > 0 && !theChoDuyet ? (
        <p className="text-[16px] font-semibold">{`${tongQuan.so_cho_duyet} đề nghị đang chờ anh/chị duyệt`}</p>
      ) : null}
      {theChoDuyet}
      {dieuKhien}
    </section>
  );
}

/** Thẻ có trạng thái cho trang Tuần này: hỏi cùng nhịp 15 giây; các thẻ chờ duyệt hiện ngay trong thẻ. */
export function TheQuangCaoHomNayTuDong() {
  const { duLieu: tq, taiLai } = useHoiDinhKyCoTai(fetchQcTongQuan, NHIP_QC_MS);
  return (
    <TheQuangCaoHomNay
      tongQuan={tq}
      theChoDuyet={<KhoiQuangCao />}
      dieuKhien={<DieuKhienQuangCao dung={tq?.dung_khan_cap} taiLai={taiLai} />}
    />
  );
}
