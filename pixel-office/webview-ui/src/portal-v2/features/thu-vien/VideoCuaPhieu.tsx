// typescript ~5.9 / src/portal-v2/features/thu-vien/VideoCuaPhieu.tsx / Nhân vật, sản phẩm chủ đã chọn cho video của một phiếu
import { Button } from '@v2/components/ui/button.js';
import { Loader2 } from 'lucide-react';
import { useState } from 'react';

import { layPhieu, type PhieuDto } from '../../api/phieuApi.js';
import { lamMoiV6, useV6 } from '../../api/useV6.js';
import { ChonVideo } from './ChonVideo.js';
import {
  chonBanDau,
  chonTuPhieu,
  type ChonVideoGiaTri,
  coVideo,
  doiVideoCuaPhieu,
  layThuVien,
  loiChon,
} from './thuVienApi.js';

/** Dải ảnh chỉ để xem: ai và món gì sẽ lên hình. */
export function DaiVideo({ video }: { video: NonNullable<PhieuDto['video']> }) {
  const trong = (khong: boolean, cau: string): string => (khong ? `Không có ${cau}` : 'Đội đề xuất');
  return (
    <div className="flex flex-wrap gap-x-6 gap-y-3" data-testid="video-cua-phieu">
      <div className="space-y-1">
        <p className="text-xs text-muted-foreground">Nhân vật</p>
        {video.nhan_vat.length === 0 ? (
          <p className="text-sm">{trong(video.khong_nguoi, 'người')}</p>
        ) : (
          <ul className="flex flex-wrap gap-2">
            {video.nhan_vat.map((n) => (
              <li key={n.nhan} className="flex items-center gap-2">
                <img src={n.anh} alt={n.ten} loading="lazy" className="size-14 rounded-lg border object-cover" />
                <span className="text-sm">
                  <span className="block font-medium">{n.ten}</span>
                  <span className="block text-xs text-muted-foreground">{n.mo_ta}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="space-y-1">
        <p className="text-xs text-muted-foreground">Sản phẩm</p>
        {video.san_pham.length === 0 ? (
          <p className="text-sm">{trong(video.khong_san_pham, 'sản phẩm')}</p>
        ) : (
          <ul className="flex flex-wrap gap-3">
            {video.san_pham.map((s) => (
              <li key={s.id} className="space-y-0.5">
                <div className="flex gap-1">
                  {s.anh.map((a) => (
                    <img key={a} src={a} alt={s.ten} loading="lazy" className="size-14 rounded-lg border object-cover" />
                  ))}
                </div>
                <p className="text-sm font-medium">{s.ten}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

function DoiVideo({ phieu, onDong }: { phieu: PhieuDto; onDong: () => void }) {
  const kq = useV6('thu-vien', layThuVien);
  const thuVien = kq?.trang === 'co' ? kq.data : null;
  const [giaTri, datGiaTri] = useState<ChonVideoGiaTri | null>(phieu.video ? chonTuPhieu(phieu.video) : null);
  const [dangLuu, datDangLuu] = useState(false);
  const [loi, datLoi] = useState('');
  if (thuVien === null) {
    return <p className="text-sm text-muted-foreground">{kq?.trang === 'loi' ? 'Chưa đọc được thư viện.' : 'Đang tải…'}</p>;
  }
  // Thẻ đã bỏ khỏi thư viện thì không chọn lại được: chỉ giữ thẻ còn có.
  const goc = giaTri ?? chonBanDau(thuVien);
  const chon = {
    ...goc,
    nhanVat: goc.nhanVat.filter((id) => thuVien.nhan_vat.some((n) => n.id === id)),
    sanPham: goc.sanPham.filter((id) => thuVien.san_pham.some((s) => s.id === id)),
  };
  const luu = async (): Promise<void> => {
    datDangLuu(true);
    const l = await doiVideoCuaPhieu(phieu.ma, chon);
    datDangLuu(false);
    datLoi(l);
    if (l) return;
    lamMoiV6();
    onDong();
  };
  return (
    <div className="space-y-3">
      <ChonVideo thuVien={thuVien} giaTri={chon} onChange={datGiaTri} />
      <p className="text-sm text-muted-foreground">
        Lưu xong, đội làm lại phần ảnh và giọng trong bảng cảnh rồi mới chạy Flow. Cảnh đã chạy thì tín dụng không hoàn lại.
      </p>
      {loi ? (
        <p role="alert" className="text-sm font-medium text-destructive">
          {loi}
        </p>
      ) : null}
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" size="sm" onClick={onDong}>
          Huỷ
        </Button>
        <Button
          type="button"
          size="sm"
          disabled={dangLuu || loiChon(chon, thuVien) !== ''}
          onClick={() => void luu()}
          data-testid="video-luu-doi"
        >
          {dangLuu ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : null}
          Lưu lựa chọn
        </Button>
      </div>
    </div>
  );
}

/** Khối trên trang phiếu. Phiếu không liên quan tới video thì không hiện gì. */
export function VideoCuaPhieu({ phieu }: { phieu: PhieuDto }) {
  const [dangDoi, datDangDoi] = useState(false);
  const daDong = phieu.trang_thai === 'done' || phieu.trang_thai === 'cancelled';
  const video = phieu.video ?? null;
  if (video === null && (daDong || !coVideo(`${phieu.tieu_de}\n${phieu.mo_ta}`))) return null;
  return (
    <section data-testid="issue-video" className="space-y-2 rounded-lg border p-3">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">Nhân vật và sản phẩm trong video</h3>
        {daDong || dangDoi ? null : (
          <Button
            type="button"
            size="sm"
            variant="outline"
            data-testid="issue-video-doi"
            onClick={() => datDangDoi(true)}
          >
            {video ? 'Đổi' : 'Chọn'}
          </Button>
        )}
      </div>
      {dangDoi ? (
        <DoiVideo phieu={phieu} onDong={() => datDangDoi(false)} />
      ) : video ? (
        <DaiVideo video={video} />
      ) : (
        <p className="text-sm text-muted-foreground">Chưa chọn. Đội sẽ tự đề xuất theo thư viện.</p>
      )}
    </section>
  );
}

/** Dải ảnh trong thẻ chờ duyệt ở Hộp thư: thấy sai người, sai món trước khi bấm Duyệt. */
export function VideoChoDuyet({ ma }: { ma: string }) {
  const kq = useV6(`phieu-video:${ma}`, (f) => layPhieu(ma, f));
  const video = kq?.trang === 'co' ? kq.data.phieu.video : null;
  return video ? <DaiVideo video={video} /> : null;
}
