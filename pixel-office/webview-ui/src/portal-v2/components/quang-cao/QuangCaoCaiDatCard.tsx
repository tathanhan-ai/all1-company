// typescript ~5.9 / src/portal-v2/components/quang-cao/QuangCaoCaiDatCard.tsx / Thẻ "Quảng cáo Facebook" trong Cài đặt
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@v2/components/ui/card.js';
import { Input } from '@v2/components/ui/input.js';
import { Check } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import {
  baoSauKhiNoi,
  batVaiMeta,
  docTien,
  gui,
  type KetQua,
  layCaiDat,
  layGioiHan,
  layTrang,
  LOAI_KET_QUA,
  loiTu,
  type QcCaiDat,
  soBuocXong,
  type TaiKhoanCaiDat,
  VAI_META,
  vietTien,
} from './qcCaiDatApi.js';

function Buoc({ so, ten, xong, children }: { so: number; ten: string; xong: boolean; children: React.ReactNode }) {
  return (
    <section className="space-y-2 rounded-lg border p-3" data-testid={`qc-buoc-${so}`}>
      <h3 className="flex items-center gap-2 text-sm font-semibold">
        <span
          className={`flex size-5 items-center justify-center rounded-full text-[11px] ${
            xong ? 'bg-emerald-600 text-white' : 'bg-muted text-muted-foreground'
          }`}
        >
          {xong ? <Check className="size-3" aria-label="Xong" /> : so}
        </span>
        {ten}
      </h3>
      <div className="space-y-2 text-xs">{children}</div>
    </section>
  );
}

function TaiKhoanKhoi({
  tk,
  s,
  lam,
  dangGui,
}: {
  tk: TaiKhoanCaiDat;
  s: QcCaiDat;
  lam: (v: () => Promise<KetQua>, xong: string) => Promise<boolean>;
  dangGui: boolean;
}) {
  const tienTe = tk.tien_te ?? 'VND';
  const [gioiHan, setGioiHan] = useState<{ gioi_han: number | null; da_chi: number } | null>(null);
  const [soGioiHan, setSoGioiHan] = useState('');
  const [trangDs, setTrangDs] = useState<{ ma: string; ten: string }[] | null>(null);
  const [loai, setLoai] = useState(tk.muc_tieu.loai ?? 'tin_nhan');
  const [gia, setGia] = useState(tk.muc_tieu.gia ? String(tk.muc_tieu.gia) : '');
  const [quyenMoi, setQuyenMoi] = useState<string[]>(tk.quyen[VAI_META] ?? []);

  return (
    <div className="space-y-2 rounded-md border bg-muted/30 p-2" data-testid={`qc-tk-${tk.ma}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium">
          {tk.ten ?? tk.ma} <span className="text-muted-foreground">({tienTe})</span>
        </span>
        <Button
          size="sm"
          variant={tk.bat ? 'outline' : 'default'}
          disabled={dangGui}
          onClick={() => void lam(() => gui('tai-khoan', { tai_khoan: tk.ma, bat: !tk.bat }), tk.bat ? 'Đã tắt' : 'Đã bật')}
        >
          {tk.bat ? 'Tắt quản lý' : 'Bật cho văn phòng quản lý'}
        </Button>
      </div>
      {tk.lech_gio_utc !== null && tk.lech_gio_utc !== 7 ? (
        <p className="text-amber-700 dark:text-amber-400">
          Tài khoản tính ngày theo múi UTC{tk.lech_gio_utc >= 0 ? '+' : ''}
          {tk.lech_gio_utc}, không phải giờ Việt Nam.
        </p>
      ) : null}

      <div className="space-y-1">
        <p className="font-medium">Giới hạn chi tiêu trên Meta (trần cuối cùng, kể cả khi máy lỗi)</p>
        {gioiHan ? (
          <p>
            Đang đặt: {vietTien(gioiHan.gioi_han, tienTe)} · đã chi {vietTien(gioiHan.da_chi, tienTe)}
          </p>
        ) : (
          <Button
            size="sm"
            variant="outline"
            disabled={dangGui}
            onClick={() =>
              void layGioiHan(tk.ma).then((r) => {
                if (r?.ok) setGioiHan(r);
              })
            }
          >
            Xem giới hạn đang đặt
          </Button>
        )}
        <div className="flex gap-2">
          <Input
            value={soGioiHan}
            onChange={(e) => setSoGioiHan(e.target.value)}
            placeholder="Ví dụ 3tr"
            className="h-8 w-40"
            aria-label="Giới hạn chi tiêu trên Meta"
          />
          <Button
            size="sm"
            disabled={dangGui || docTien(soGioiHan) === null}
            onClick={() =>
              void lam(() => gui('gioi-han', { tai_khoan: tk.ma, so: docTien(soGioiHan) }), 'Đã đặt giới hạn chi trên Meta').then(
                () => void layGioiHan(tk.ma).then((r) => r?.ok && setGioiHan(r)),
              )
            }
          >
            Đặt
          </Button>
        </div>
      </div>

      <div className="space-y-1">
        <p className="font-medium">Mục tiêu</p>
        <div className="flex flex-wrap gap-2">
          <select
            value={loai}
            onChange={(e) => setLoai(e.target.value)}
            className="h-8 rounded-md border bg-background px-2"
            aria-label="Loại kết quả"
          >
            {LOAI_KET_QUA.map((l) => (
              <option key={l.ma} value={l.ma}>
                {l.ten}
              </option>
            ))}
          </select>
          <Input
            value={gia}
            onChange={(e) => setGia(e.target.value)}
            placeholder="Giá mỗi kết quả, ví dụ 25k"
            className="h-8 w-48"
            aria-label="Giá mục tiêu"
          />
          <Button
            size="sm"
            disabled={dangGui || docTien(gia) === null}
            onClick={() => void lam(() => gui('muc-tieu', { tai_khoan: tk.ma, loai, gia: docTien(gia) }), 'Đã lưu mục tiêu')}
          >
            Lưu
          </Button>
        </div>
      </div>

      <div className="space-y-1">
        <p className="font-medium">Trang đứng tên quảng cáo mới: {tk.trang.ten ?? 'chưa chọn'}</p>
        {trangDs ? (
          <div className="flex flex-wrap gap-1">
            {trangDs.map((t) => (
              <Button
                key={t.ma}
                size="sm"
                variant={t.ma === tk.trang.ma ? 'default' : 'outline'}
                disabled={dangGui}
                onClick={() => void lam(() => gui('trang', { tai_khoan: tk.ma, trang: t.ma }), `Đã chọn Trang ${t.ten}`)}
              >
                {t.ten}
              </Button>
            ))}
            {trangDs.length === 0 ? <span>Chưa có Trang nào được giao cho người dùng hệ thống.</span> : null}
          </div>
        ) : (
          <Button
            size="sm"
            variant="outline"
            disabled={dangGui}
            onClick={() => void layTrang(tk.ma).then((r) => setTrangDs(r?.ok ? r.trang : []))}
          >
            Chọn Trang
          </Button>
        )}
      </div>

      <div className="space-y-1">
        <p className="font-medium">Chiến dịch giao cho văn phòng</p>
        {tk.chien_dich.length === 0 ? (
          <p className="text-muted-foreground">Máy đang thu danh sách chiến dịch, đợi chừng một phút.</p>
        ) : (
          tk.chien_dich.map((c) => (
            <label key={c.ma} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={c.quan_ly}
                disabled={dangGui}
                onChange={() =>
                  void lam(
                    () => gui('giao', { tai_khoan: tk.ma, chien_dich: c.quan_ly ? [] : [c.ma], bo_giao: c.quan_ly ? [c.ma] : [] }),
                    c.quan_ly ? 'Đã thôi giao' : 'Đã giao',
                  )
                }
              />
              {c.ten ?? c.ma} <span className="text-muted-foreground">({c.trang_thai ?? ''})</span>
            </label>
          ))
        )}
      </div>

      <div className="space-y-1">
        <p className="font-medium">Nhân sự Quảng cáo Facebook được làm gì trên tài khoản này</p>
        <div className="flex flex-wrap gap-3">
          {s.quyen_co.map((q) => (
            <label key={q} className="flex items-center gap-1">
              <input
                type="checkbox"
                checked={quyenMoi.includes(q)}
                onChange={() => setQuyenMoi((cu) => (cu.includes(q) ? cu.filter((x) => x !== q) : [...cu, q]))}
              />
              {s.ten_quyen[q] ?? q}
            </label>
          ))}
        </div>
        <Button
          size="sm"
          variant="outline"
          disabled={dangGui}
          onClick={() => void lam(() => gui('quyen', { vai: VAI_META, tai_khoan: tk.ma, quyen: quyenMoi }), 'Đã lưu quyền')}
        >
          Lưu quyền
        </Button>
      </div>
    </div>
  );
}

export interface QuangCaoCaiDatCardProps {
  initial?: QcCaiDat | null;
  fetchImpl?: typeof fetch;
}

/** Cài phòng Quảng cáo Facebook trên web: AI chuẩn bị Business, chủ dán mã, chọn trần, giao chiến dịch, bật nhân sự. */
export function QuangCaoCaiDatCard({ initial = null, fetchImpl = fetch }: QuangCaoCaiDatCardProps) {
  const [s, setS] = useState<QcCaiDat | null>(initial);
  const [ten, setTen] = useState('');
  const [ma, setMa] = useState('');
  const [tran, setTran] = useState({ ngay: '', cung: '', thau: '', nghiMin: '5', nghiMax: '30' });
  const [dangGui, setDangGui] = useState(false);
  const [loi, setLoi] = useState('');
  const [bao, setBao] = useState('');

  const tai = useCallback(async () => {
    const r = await layCaiDat(fetchImpl);
    if (r?.ok) setS(r);
  }, [fetchImpl]);

  useEffect(() => {
    if (!initial) void tai();
    const id = setInterval(() => void tai(), 10_000);
    return () => clearInterval(id);
  }, [initial, tai]);

  const lam = useCallback(
    async (viec: () => Promise<KetQua>, xong: string | ((kq: KetQua) => string)) => {
      setDangGui(true);
      setLoi('');
      setBao('');
      try {
        const kq = await viec();
        if (!kq.ok) {
          setLoi(loiTu(kq));
          return false;
        }
        setBao(typeof xong === 'string' ? xong : xong(kq));
        await tai();
        return true;
      } finally {
        setDangGui(false);
      }
    },
    [tai],
  );

  const tienTe = s?.tai_khoan.find((t) => t.bat)?.tien_te ?? s?.tai_khoan[0]?.tien_te ?? 'VND';
  const tranHien = s?.tran.find((t) => t.tien_te === tienTe);

  return (
    <Card className="py-4" data-testid="v2-qc-cai-dat-card">
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-sm font-semibold">Quảng cáo Facebook</CardTitle>
          <Badge variant={soBuocXong(s) === 5 ? 'default' : 'outline'} className="text-[11px]">
            {soBuocXong(s)}/5 bước
          </Badge>
        </div>
        <CardDescription className="text-xs">
          Văn phòng đọc số, đề nghị và làm quảng cáo trên tài khoản của shop. Tiền luôn nằm dưới trần anh/chị đặt;
          xoá, đổi đối tượng, đổi nội dung và quảng cáo mới luôn chờ anh/chị duyệt.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {loi ? (
          <p role="alert" className="text-xs text-red-600 dark:text-red-400">
            {loi}
          </p>
        ) : null}
        {bao ? (
          <p role="status" className="text-xs text-emerald-700 dark:text-emerald-400">
            {bao}
          </p>
        ) : null}

        <Buoc so={1} ten="Chuẩn bị trong Business" xong={Boolean(s?.buoc.ket_noi)}>
          <p>
            Cần một ứng dụng loại Business và một người dùng hệ thống được giao tài khoản quảng cáo và Trang. AI làm
            giúp trên Chrome đã đăng nhập (Chrome trên máy chủ phải đang mở và nối Claude); trước mỗi lần bấm Tạo, AI
            hỏi anh/chị. Bấm nút này cũng bật luôn nhân sự Quảng cáo Facebook nếu chưa bật.
          </p>
          <Button
            size="sm"
            variant="outline"
            disabled={dangGui}
            onClick={() =>
              void lam(
                async () => {
                  // Skill chuẩn bị Business chỉ có trong công ty khi vai Quảng cáo Facebook đã bật: bật trước.
                  if (!s?.vai_bat) {
                    const bat = await batVaiMeta(fetchImpl);
                    if (!bat.ok) return bat;
                  }
                  return gui('nho-chuan-bi', {});
                },
                'Đã nhờ CEO. AI được bấm trong Business 2 giờ; xem tiến độ ở đoạn chat Quảng cáo Facebook.',
              )
            }
          >
            Nhờ AI chuẩn bị
          </Button>
        </Buoc>

        <Buoc so={2} ten="Dán mã truy cập" xong={Boolean(s?.buoc.ket_noi)}>
          <p>
            Trong Business, ở người dùng hệ thống, anh/chị bấm "Tạo mã" (thời hạn Không bao giờ; quyền ads_management,
            ads_read, business_management, pages_show_list, pages_read_engagement, pages_manage_ads), sao chép rồi dán vào
            đây. Mã được mã hoá trên máy, AI không đọc được. Lần nối đầu, văn phòng đặt sẵn mức an toàn: bật Chạy thử,
            trần 100.000đ/ngày và 150.000đ trần cứng, bật tài khoản và chọn Trang khi chỉ có một; anh/chị sửa lại được.
          </p>
          {s?.ket_noi.map((k) => (
            <p key={k.id}>
              Đã nối: {k.ten} · {k.trang_thai === 'hoat_dong' ? 'đang hoạt động' : 'cần cấp lại quyền'}
            </p>
          ))}
          <div className="flex flex-wrap gap-2">
            <Input value={ten} onChange={(e) => setTen(e.target.value)} placeholder="Tên gọi, ví dụ Shop" className="h-8 w-40" />
            <Input
              type="password"
              autoComplete="off"
              value={ma}
              onChange={(e) => setMa(e.target.value)}
              placeholder="Dán mã truy cập"
              className="h-8 w-64"
              aria-label="Mã truy cập Meta"
            />
            <Button
              size="sm"
              disabled={dangGui || ma.trim().length < 20}
              onClick={() =>
                void lam(() => gui('ket-noi', { ten: ten || 'Meta', ma_truy_cap: ma.trim() }), baoSauKhiNoi).then(
                  (ok) => ok && setMa(''),
                )
              }
            >
              Nối
            </Button>
          </div>
        </Buoc>

        <Buoc so={3} ten="Tài khoản, giới hạn chi, mục tiêu, Trang, chiến dịch, quyền" xong={Boolean(s?.buoc.tai_khoan && s?.buoc.giao)}>
          {s && s.tai_khoan.length > 0 ? (
            s.tai_khoan.map((tk) => <TaiKhoanKhoi key={tk.ma} tk={tk} s={s} lam={lam} dangGui={dangGui} />)
          ) : (
            <p className="text-muted-foreground">Nối mã ở bước 2 thì tài khoản hiện ở đây.</p>
          )}
        </Buoc>

        <Buoc so={4} ten="Trần tiền của văn phòng" xong={Boolean(s?.buoc.tran)}>
          {tranHien ? (
            <p>
              Đang đặt ({tienTe}): ngày {vietTien(tranHien.tran_ngay, tienTe)}, cứng {vietTien(tranHien.tran_cung, tienTe)},
              giá thầu {vietTien(tranHien.tran_gia_thau, tienTe)}, nghỉ {tranHien.nghi_min}–{tranHien.nghi_max} giây giữa
              hai lần sửa.
            </p>
          ) : null}
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            <Input value={tran.ngay} onChange={(e) => setTran({ ...tran, ngay: e.target.value })} placeholder="Trần ngày, 100k" aria-label="Trần ngày" />
            <Input value={tran.cung} onChange={(e) => setTran({ ...tran, cung: e.target.value })} placeholder="Trần cứng, 150k" aria-label="Trần cứng" />
            <Input value={tran.thau} onChange={(e) => setTran({ ...tran, thau: e.target.value })} placeholder="Trần giá thầu" aria-label="Trần giá thầu" />
            <Input value={tran.nghiMin} onChange={(e) => setTran({ ...tran, nghiMin: e.target.value })} placeholder="Nghỉ ít nhất (giây)" aria-label="Nghỉ ít nhất" />
            <Input value={tran.nghiMax} onChange={(e) => setTran({ ...tran, nghiMax: e.target.value })} placeholder="Nghỉ nhiều nhất (giây)" aria-label="Nghỉ nhiều nhất" />
          </div>
          <Button
            size="sm"
            disabled={dangGui || docTien(tran.ngay) === null}
            onClick={() =>
              void lam(
                () =>
                  gui('tran', {
                    tien_te: tienTe,
                    tran_ngay: docTien(tran.ngay),
                    tran_cung: docTien(tran.cung) ?? undefined,
                    tran_gia_thau: docTien(tran.thau) ?? undefined,
                    nghi_min: Number(tran.nghiMin) || 0,
                    nghi_max: Number(tran.nghiMax) || 0,
                  }),
                'Đã lưu trần tiền',
              )
            }
          >
            Lưu trần
          </Button>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={Boolean(s?.chay_thu)}
              disabled={dangGui}
              onChange={() => void lam(() => gui('chay-thu', { bat: !s?.chay_thu }), s?.chay_thu ? 'Đã tắt chạy thử' : 'Đã bật chạy thử')}
            />
            Chạy thử: văn phòng xét và xin duyệt như thật nhưng không gửi gì lên Facebook
          </label>
        </Buoc>

        <Buoc so={5} ten="Bật nhân sự Quảng cáo Facebook" xong={Boolean(s?.vai_bat)}>
          <p>
            Bật ở bậc {s?.cap ?? 1}: mọi thay đổi tiền chờ anh/chị bấm Duyệt. Khi đội làm đều tay, anh/chị cho lên bậc
            cao hơn ở trang quảng cáo.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" disabled={dangGui || Boolean(s?.vai_bat)} onClick={() => void lam(() => batVaiMeta(fetchImpl), 'Đã bật nhân sự')}>
              {s?.vai_bat ? 'Đã bật' : 'Bật nhân sự'}
            </Button>
            <Button size="sm" variant="outline" disabled={dangGui} onClick={() => void lam(() => gui('thu-ngay', {}), 'Máy sẽ thu số trong vài giây')}>
              Thu số ngay
            </Button>
          </div>
        </Buoc>
      </CardContent>
    </Card>
  );
}
