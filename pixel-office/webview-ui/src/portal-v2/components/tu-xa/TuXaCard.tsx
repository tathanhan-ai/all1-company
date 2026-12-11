// typescript ~5.9 / src/portal-v2/components/tu-xa/TuXaCard.tsx / Thẻ "Truy cập từ xa" trong trang Cài đặt
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import { useCallback, useEffect, useState } from 'react';

import {
  batTuXa,
  caiCloudflared,
  type CheDoTunnel,
  datMatKhauTuXa,
  fetchTuXa,
  laTrenMayChu,
  loiTu,
  luuCauHinhTuXa,
  MAT_KHAU_TOI_THIEU,
  taoQrDiaChi,
  TU_XA_POLL_MS,
  type TuXaStatus,
  tuXaView,
} from './tuXaApi.js';

const TONE_VARIANT = {
  ready: 'default',
  busy: 'secondary',
  error: 'destructive',
  idle: 'outline',
} as const;

export interface TuXaCardProps {
  initialStatus?: TuXaStatus | null;
  /** Mặc định đọc `window.location.hostname`; test truyền vào. */
  hostname?: string;
  fetchImpl?: typeof fetch;
}

/**
 * Bật tắt Cloudflare Tunnel cho web và đặt mật khẩu đăng nhập từ xa. Đi qua tunnel thì cổng 3100 đòi mật khẩu
 * (dangNhapTuXa.ts, cách làm của 9router); mọi nút đổi chỉ dùng được ngay trên máy chủ.
 */
export function TuXaCard({ initialStatus = null, hostname, fetchImpl = fetch }: TuXaCardProps) {
  const trenMay = laTrenMayChu(
    hostname ?? (typeof window !== 'undefined' ? window.location.hostname : ''),
  );
  const [status, setStatus] = useState<TuXaStatus | null>(initialStatus);
  const [cheDo, setCheDo] = useState<CheDoTunnel>(initialStatus?.che_do ?? 'quick');
  const [tenMien, setTenMien] = useState(initialStatus?.ten_mien ?? '');
  const [maTunnel, setMaTunnel] = useState('');
  const [mk, setMk] = useState('');
  const [mk2, setMk2] = useState('');
  const [dangGui, setDangGui] = useState(false);
  const [loi, setLoi] = useState('');
  const [bao, setBao] = useState('');
  const [qr, setQr] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const s = await fetchTuXa(fetchImpl);
    if (s) setStatus(s);
  }, [fetchImpl]);

  useEffect(() => {
    if (!initialStatus) void refresh();
    const id = setInterval(() => void refresh(), TU_XA_POLL_MS);
    return () => clearInterval(id);
  }, [initialStatus, refresh]);

  useEffect(() => {
    if (status) {
      setCheDo(status.che_do);
      setTenMien((cu) => cu || status.ten_mien);
    }
    // Chỉ lấy giá trị đã lưu lần đầu; sau đó ô nhập là của người đang gõ.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status?.che_do]);

  const view = tuXaView(status);
  const diaChi = status?.dia_chi ?? '';

  useEffect(() => {
    let conDung = true;
    if (!diaChi) {
      setQr(null);
      return;
    }
    void taoQrDiaChi(diaChi).then((anh) => {
      if (conDung) setQr(anh);
    });
    return () => {
      conDung = false;
    };
  }, [diaChi]);

  async function lam(
    viec: () => Promise<{ ok: boolean; status: number; data: Record<string, unknown> }>,
    xong: string,
  ) {
    setDangGui(true);
    setLoi('');
    setBao('');
    try {
      const kq = await viec();
      if (!kq.ok) {
        setLoi(loiTu(kq));
        return false;
      }
      setBao(xong);
      await refresh();
      return true;
    } finally {
      setDangGui(false);
    }
  }

  const khoaDoi = !trenMay || dangGui;

  return (
    <Card className="py-4" data-testid="v2-tu-xa-card">
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-sm font-semibold">
            Truy cập từ xa (Cloudflare Tunnel)
          </CardTitle>
          <Badge variant={TONE_VARIANT[view.tone]} className="text-[11px]">
            {view.label}
          </Badge>
        </div>
        <CardDescription className="text-xs">
          Mở văn phòng trên điện thoại hay máy khác qua Cloudflare Tunnel, không cần mở cổng trên
          VPS. Ai vào qua đường này cũng phải nhập mật khẩu; sai nhiều lần thì bị khoá tạm.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        {!trenMay ? (
          <p className="rounded-md bg-muted p-2 text-xs" role="note">
            Anh/chị đang vào từ xa: chỉ xem được. Bật tắt và đổi cấu hình phải làm ngay trên máy
            chủ.
          </p>
        ) : null}

        {status?.dia_chi ? (
          <p className="text-xs">
            Địa chỉ:{' '}
            <a
              className="font-medium text-primary underline"
              href={status.dia_chi}
              target="_blank"
              rel="noreferrer"
            >
              {status.dia_chi}
            </a>
          </p>
        ) : null}
        {qr ? (
          <figure className="flex flex-col items-start gap-1">
            <img
              src={qr}
              alt={`Mã QR mở ${diaChi}`}
              width={176}
              height={176}
              className="rounded-md border bg-white p-1"
              data-testid="v2-tu-xa-qr"
            />
            <figcaption className="text-xs text-muted-foreground">
              Quét bằng camera điện thoại để mở văn phòng, rồi nhập mật khẩu.
              {status?.che_do === 'quick'
                ? ' Địa chỉ nhanh đổi mỗi lần tunnel chạy lại, mã QR đổi theo.'
                : ''}
            </figcaption>
          </figure>
        ) : null}

        <section className="space-y-2">
          <div className="font-medium">1. Mật khẩu đăng nhập từ xa</div>
          <p className="text-xs text-muted-foreground">
            {status?.da_dat_mat_khau
              ? 'Đã đặt. Đặt lại thì mọi máy đang đăng nhập phải vào lại.'
              : 'Chưa đặt: từ xa chưa ai vào được.'}{' '}
            <a className="text-primary underline" href="/tai-khoan">
              Đổi mật khẩu, đăng xuất mọi máy
            </a>
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            <div className="space-y-1">
              <Label htmlFor="tu-xa-mk">Mật khẩu mới (ít nhất {MAT_KHAU_TOI_THIEU} ký tự)</Label>
              <Input
                id="tu-xa-mk"
                type="password"
                autoComplete="new-password"
                value={mk}
                disabled={khoaDoi}
                onChange={(e) => setMk(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="tu-xa-mk2">Gõ lại mật khẩu</Label>
              <Input
                id="tu-xa-mk2"
                type="password"
                autoComplete="new-password"
                value={mk2}
                disabled={khoaDoi}
                onChange={(e) => setMk2(e.target.value)}
              />
            </div>
          </div>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={khoaDoi || mk.length < MAT_KHAU_TOI_THIEU || mk !== mk2}
            onClick={async () => {
              if (await lam(() => datMatKhauTuXa(mk, fetchImpl), 'Đã đặt mật khẩu.')) {
                setMk('');
                setMk2('');
              }
            }}
          >
            {status?.da_dat_mat_khau ? 'Đặt lại mật khẩu' : 'Đặt mật khẩu'}
          </Button>
        </section>

        <section className="space-y-2">
          <div className="font-medium">2. Công cụ cloudflared</div>
          {status?.cloudflared ? (
            <p className="text-xs text-muted-foreground">Đã có trên máy.</p>
          ) : (
            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">
                Chưa có. Bấm cài để tải bản chính thức của Cloudflare (máy kiểm chữ ký số trước khi
                giữ lại).
              </p>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={khoaDoi || Boolean(status?.dang_cai_cloudflared)}
                onClick={() => void lam(() => caiCloudflared(fetchImpl), 'Đang cài cloudflared...')}
              >
                {status?.dang_cai_cloudflared ? 'Đang cài...' : 'Cài cloudflared'}
              </Button>
              {status?.loi_cai_cloudflared ? (
                <p className="text-xs text-destructive" role="alert">
                  {status.loi_cai_cloudflared}
                </p>
              ) : null}
            </div>
          )}
        </section>

        <section className="space-y-2">
          <div className="font-medium">3. Kiểu tunnel</div>
          <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Kiểu tunnel">
            <Button
              type="button"
              size="sm"
              variant={cheDo === 'quick' ? 'default' : 'outline'}
              role="radio"
              aria-checked={cheDo === 'quick'}
              disabled={khoaDoi}
              onClick={() => setCheDo('quick')}
            >
              Địa chỉ nhanh
            </Button>
            <Button
              type="button"
              size="sm"
              variant={cheDo === 'named' ? 'default' : 'outline'}
              role="radio"
              aria-checked={cheDo === 'named'}
              disabled={khoaDoi}
              onClick={() => setCheDo('named')}
            >
              Tên miền riêng
            </Button>
          </div>
          {cheDo === 'quick' ? (
            <p className="text-xs text-muted-foreground">
              Không cần tài khoản Cloudflare. Địa chỉ dạng *.trycloudflare.com và đổi mỗi lần tunnel
              chạy lại; địa chỉ mới được gửi qua bot Telegram đã ghép.
            </p>
          ) : (
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="space-y-1">
                <Label htmlFor="tu-xa-ten-mien">Tên miền</Label>
                <Input
                  id="tu-xa-ten-mien"
                  placeholder="office.ten-mien.vn"
                  value={tenMien}
                  disabled={khoaDoi}
                  onChange={(e) => setTenMien(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <Label htmlFor="tu-xa-ma">Mã tunnel (Cloudflare Zero Trust)</Label>
                <Input
                  id="tu-xa-ma"
                  type="password"
                  autoComplete="off"
                  value={maTunnel}
                  disabled={khoaDoi}
                  placeholder={
                    status?.co_ma_tunnel ? 'Đã lưu, dán mã mới để thay' : 'Dán mã bắt đầu bằng eyJ'
                  }
                  onChange={(e) => setMaTunnel(e.target.value)}
                />
              </div>
            </div>
          )}
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={khoaDoi}
            onClick={async () => {
              if (
                await lam(
                  () =>
                    luuCauHinhTuXa(
                      {
                        che_do: cheDo,
                        ten_mien: cheDo === 'named' ? tenMien : '',
                        ma_tunnel: cheDo === 'named' ? maTunnel : '',
                      },
                      fetchImpl,
                    ),
                  'Đã lưu cấu hình.',
                )
              ) {
                setMaTunnel('');
              }
            }}
          >
            Lưu cấu hình
          </Button>
        </section>

        <section className="flex flex-wrap items-center gap-2 border-t pt-3">
          {status?.tunnel_bat ? (
            <Button
              type="button"
              variant="destructive"
              disabled={khoaDoi}
              onClick={() => void lam(() => batTuXa(false, fetchImpl), 'Đã tắt truy cập từ xa.')}
            >
              Tắt truy cập từ xa
            </Button>
          ) : (
            <Button
              type="button"
              disabled={khoaDoi || !view.batDuoc}
              onClick={() =>
                void lam(() => batTuXa(true, fetchImpl), 'Đã bật, tunnel lên trong khoảng 10 giây.')
              }
            >
              Bật truy cập từ xa
            </Button>
          )}
          {!view.batDuoc && !status?.tunnel_bat ? (
            <span className="text-xs text-muted-foreground">
              Còn thiếu: {view.thieu.join(', ')}
            </span>
          ) : null}
        </section>

        {loi ? (
          <p className="text-xs text-destructive" role="alert">
            {loi}
          </p>
        ) : null}
        {bao ? (
          <p className="text-xs text-primary" role="status">
            {bao}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
