// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Video.test.tsx / vitest
// Watch the team's videos on the web; a member chat's question goes through the CEO (2026-12-07).
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { formatSize, type VideoItem } from '@v2/features/approvals/videoApi.js';
import { VideoGalleryView } from '@v2/features/approvals/VideoGallery.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';

const VIDEO: VideoItem = {
  ma_bai: 'T1214-15',
  phieu: '261212-07',
  gio_dang: '2026-12-16T20:00:00+07:00',
  gio_chu: 'Thứ Tư, 8 giờ tối',
  tieu_de: 'Shop nhắn mà khách không thấy tin?',
  trang_thai: 'da_hen',
  duong_dan: 'campaigns/tuan-2026-12-14/T1214-15/reel-1612.mp4',
  kich_thuoc: 23147445,
  url: '/api/v5/video/tep?duong=campaigns%2Freel-1612.mp4',
  bia: '/api/v5/video/bia?duong=campaigns%2Freel-1612.mp4',
};

describe('Video sắp đăng', () => {
  it('mở trang chỉ tải ảnh bìa, không tải video nào', () => {
    expect(formatSize(1225756)).toBe('1.2 MB');
    expect(formatSize(2048)).toBe('2 KB');
    const html = renderToStaticMarkup(
      <VideoGalleryView
        videos={[VIDEO, { ...VIDEO, ma_bai: 'T1214-20', trang_thai: 'cho_duyet' }]}
        onXemBai={() => {}}
      />,
    );
    expect(html).not.toContain('<video');
    expect(html).not.toContain('/api/v5/video/tep');
    expect(html.match(/loading="lazy"/g)).toHaveLength(2);
    expect(html).toContain('Thứ Tư, 8 giờ tối');
    expect(html).toContain('Đã hẹn giờ');
    expect(html).toContain('Chờ anh/chị duyệt');
    expect(html).toContain('22.1 MB');
    expect(html).toContain('Xem &amp; duyệt');
    expect(renderToStaticMarkup(<VideoGalleryView videos={[]} />)).toContain('Chưa có video nào sắp đăng');
    expect(renderToStaticMarkup(<VideoGalleryView videos={null} />)).toContain('Chưa đọc được danh sách video');
  });

  it('bấm phát thì chỉ video đó được tải, phát ngay trong trang cả trên iPhone', () => {
    const html = renderToStaticMarkup(
      <VideoGalleryView
        videos={[VIDEO, { ...VIDEO, ma_bai: 'T1214-20' }]}
        phatBanDau={`${VIDEO.ma_bai}:${VIDEO.duong_dan}`}
      />,
    );
    expect(html.match(/<video/g)).toHaveLength(1);
    expect(html).toMatch(/playsinline=""/i);
    expect(html).toContain(`src="${VIDEO.url}"`);
  });
});

describe('A member chat asks the owner', () => {
  it('says the CEO carries the answer and offers "Giao CEO xử lý"', () => {
    const batch: VnPendingQuestionBatch = {
      question_id: 'q-sx',
      session_id: 'sid-sx',
      role_slug: 'san-xuat',
      role_title: 'Sản xuất video',
      status: 'cho_web',
      cach_nhan: 'truc_ban',
      questions: [
        {
          question: 'Ai mở lại đoạn chat này với công cụ chạy lệnh?',
          header: 'Bước tiếp',
          options: [{ label: 'CEO xử lý' }, { label: 'Tôi tự xử lý' }],
        },
      ],
    };
    const html = renderToStaticMarkup(
      <DecisionResolverCard batch={batch} onSubmit={() => {}} onDelegateToClaude={() => {}} />,
    );
    expect(html).toContain('Sản xuất video');
    expect(html).toContain('CEO chuyển câu trả lời tới đoạn chat');
    expect(html).toContain('Giao CEO xử lý');
  });
});
