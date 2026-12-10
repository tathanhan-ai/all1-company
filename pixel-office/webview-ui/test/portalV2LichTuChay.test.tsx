// typescript ~5.9 / pixel-office/webview-ui/test/portalV2LichTuChay.test.tsx / vitest
// Trang Lịch tự chạy: việc mỗi ngày xếp theo giờ, việc theo tuần riêng, vòng đăng bài Fanpage bằng lời dễ hiểu.
import { boGioCuoi, buocVongTuan, chiaLich, gioTuMoTa } from '@v2/features/routines/lichLogic.js';
import { describe, expect, it } from 'vitest';

const r = (ma: string, mo_ta: string) => ({ ma, vai: 'ceo', ky_nang: 'k', mo_ta });

describe('lichLogic', () => {
  it('việc có giờ xếp theo giờ, việc không giờ để riêng', () => {
    const { hangNgay, khac } = chiaLich([
      r('a', 'Quét nỗi đau 08:00'),
      r('b', 'Soát cấu hình 07:30'),
      r('c', 'Soi đối thủ đầu tuần Thứ Hai'),
      r('d', 'Tổng kết 21:00'),
    ]);
    expect(hangNgay.map((x) => x.ma)).toEqual(['b', 'a', 'd']);
    expect(khac.map((x) => x.ma)).toEqual(['c']);
  });

  it('đọc giờ, bỏ giờ lặp ở cuối mô tả', () => {
    expect(gioTuMoTa('Tổng kết điều hành ngày 21:00 cho CEO')).toBe('21:00');
    expect(gioTuMoTa('Không có giờ')).toBe('—');
    expect(boGioCuoi('Quét 3 nỗi đau nguyên văn có link nguồn 08:00')).toBe('Quét 3 nỗi đau nguyên văn có link nguồn');
    expect(boGioCuoi('Tổng kết điều hành ngày 21:00 cho CEO')).toBe('Tổng kết điều hành ngày 21:00 cho CEO');
  });

  it('bước vòng tuần có tên dễ hiểu, bước lạ giữ mã và không bịa giờ', () => {
    expect(buocVongTuan('gui-lo').ten).toContain('duyệt lô bài');
    expect(buocVongTuan('gui-lo').khi).toBe('Chủ nhật, 5 giờ chiều');
    expect(buocVongTuan('buoc-moi')).toEqual({ ten: 'buoc-moi', khi: '' });
  });
});
