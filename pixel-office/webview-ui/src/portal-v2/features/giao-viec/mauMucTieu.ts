// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/giao-viec/mauMucTieu.ts / Mẫu mục tiêu, chip hạn và ngân sách của phần 6 dòng

export const GOAL_TEMPLATES = [
  {
    label: 'Chiến dịch Video ngắn TikTok/Reels',
    mucTieu:
      'Sản xuất 5 kịch bản video ngắn 45 giây thu hút khách mới và chuyển đổi tin nhắn tư vấn',
    han: '3 ngày',
    nganSach: '1000000',
    rangBuoc: 'Đúng bảng giá công ty, câu mở đầu tự nhiên, không dùng từ phóng đại',
    xongKhi: 'Đạt từ 8/10 điểm chấm chéo và có link bài đăng thực tế',
    canDuyet: 'Kịch bản chốt cuối và ngân sách chạy thử trước khi bật',
  },
  {
    label: 'Chuỗi bài mở bán & trang VietQR',
    mucTieu:
      'Lên chuỗi 4 bài giới thiệu sản phẩm chủ lực trên Fanpage kèm trang đặt hàng thanh toán VietQR',
    han: '5 ngày',
    nganSach: '2000000',
    rangBuoc: 'Bám sát ưu đãi thật của tháng này, kiểm tra kỹ mã QR trước khi lên bài',
    xongKhi: 'Trang bán hoạt động mượt và 4 bài viết đạt chuẩn kiểm duyệt',
    canDuyet: 'Mức ưu đãi, bài đăng công khai và ngân sách quảng cáo',
  },
  {
    label: 'Quét vấn đề khách & tối ưu Quảng cáo',
    mucTieu:
      'Tổng hợp 5 câu hỏi khách hay băn khoăn nhất để làm bộ câu trả lời mẫu và bài quảng cáo tin nhắn',
    han: 'Trong ngày',
    nganSach: '500000',
    rangBuoc: 'Chỉ trích dẫn phản hồi thực tế của khách, giọng tư vấn chân thành',
    xongKhi: 'Có bảng câu trả lời mẫu cho Sale và 1 mẫu quảng cáo đạt điểm duyệt',
    canDuyet: 'Ngân sách chạy thử 500.000đ và nội dung tin nhắn mẫu',
  },
] as const;

export const DEADLINE_CHIPS = ['Trong ngày', '3 ngày', '5 ngày', '7 ngày', '14 ngày'] as const;
export const BUDGET_CHIPS = [
  { label: '0đ (Nội bộ)', value: '0' },
  { label: '500k', value: '500000' },
  { label: '1 triệu', value: '1000000' },
  { label: '2 triệu', value: '2000000' },
  { label: '5 triệu', value: '5000000' },
] as const;

/** Giá trị đầu của phần 6 dòng. Ngân sách 0: điền sẵn số dương sẽ biến mọi việc giao CEO thành Làn Đỏ. */
export const SAU_DONG_BAN_DAU = {
  han: '3 ngày',
  nganSach: '0',
  rangBuoc: 'Đúng sự thật bảng giá công ty, không dùng từ sáo rỗng',
  xongKhi: 'Đạt từ 8/10 điểm chấm chéo và có link nghiệm thu thật',
  canDuyet: 'Bài chốt cuối và ngân sách chạy thử',
} as const;
