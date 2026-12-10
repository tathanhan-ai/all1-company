// typescript ~5.9 / src/portal-v2/components/khoi-dong/ManHinhKhoiDong.tsx / Không bao giờ để trang trắng: chưa có quyền
// thì nói cách vào lại; giao diện lỗi khi hiện thì nói tải lại.
import { Component, type ErrorInfo, type ReactNode } from 'react';

import { CAU_MO_LAI_LINK, dongLoiHienTrang } from '../../../transport/kiemQuyen.js';

function KhungThongBao({ tieuDe, dong, testId }: { tieuDe: string; dong: string[]; testId: string }) {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-background p-6 text-foreground" data-testid={testId}>
      <div className="max-w-md space-y-3 rounded-xl border bg-card p-6 shadow-sm" role="alert">
        <p className="text-lg font-semibold">{tieuDe}</p>
        {dong.map((d) => (
          <p key={d} className="text-sm leading-relaxed text-muted-foreground">
            {d}
          </p>
        ))}
      </div>
    </div>
  );
}

/** Trang mở không có mã đăng nhập và trình duyệt chưa có cookie hợp lệ (máy chủ trả 401). */
export function ManHinhKhongCoQuyen() {
  return (
    <KhungThongBao
      tieuDe="Trình duyệt này chưa đăng nhập văn phòng"
      dong={[`${CAU_MO_LAI_LINK}.`]}
      testId="trang-khong-co-quyen"
    />
  );
}

interface ChanTrangTrangProps {
  coMaTrongLink: boolean;
  children?: ReactNode;
}

interface ChanTrangTrangState {
  loi: boolean;
}

/**
 * React 19 gỡ cả cây khi một lỗi lúc hiện không ai bắt, để lại `#root` rỗng (trang trắng). Chốt này bắt lỗi đó và
 * hiện câu tiếng Việt thay vào; lỗi vẫn được ghi ra bảng điều khiển để người cài đặt xem.
 */
export class ChanTrangTrang extends Component<ChanTrangTrangProps, ChanTrangTrangState> {
  state: ChanTrangTrangState = { loi: false };

  static getDerivedStateFromError(): ChanTrangTrangState {
    return { loi: true };
  }

  componentDidCatch(error: unknown, info: ErrorInfo): void {
    console.error('[Webview] Giao diện lỗi khi hiện:', error, info.componentStack);
  }

  render(): ReactNode {
    if (this.state.loi) {
      return (
        <KhungThongBao
          tieuDe="Trang văn phòng chưa hiện được"
          dong={dongLoiHienTrang(this.props.coMaTrongLink)}
          testId="trang-loi-hien"
        />
      );
    }
    return this.props.children;
  }
}
