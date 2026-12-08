// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Video.test.tsx / vitest
// Watch the team's videos on the web; a member chat's question goes through the CEO (2026-12-07).
import { DecisionResolverCard } from '@v2/components/decisions/DecisionResolverCard.js';
import { formatSize, videoKind } from '@v2/features/approvals/videoApi.js';
import { VideoGalleryView } from '@v2/features/approvals/VideoGallery.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import type { VnPendingQuestionBatch } from '../src/hooks/useExtensionMessages.js';

describe('Video gallery', () => {
  it('reads sizes and kinds', () => {
    expect(formatSize(1225756)).toBe('1.2 MB');
    expect(formatSize(2048)).toBe('2 KB');
    expect(videoKind('final.mp4')).toBe('Bản cuối');
    expect(videoKind('nhap.mp4')).toBe('Bản nháp');
    expect(videoKind('ND-01.mp4')).toBe('ND-01.mp4');
  });

  it('plays each video inline, phones included', () => {
    const html = renderToStaticMarkup(
      <VideoGalleryView
        videos={[
          {
            duong_dan: 'thanh-pham/261207-14d/final.mp4',
            ten: 'final.mp4',
            thu_muc: 'thanh-pham/261207-14d',
            phieu: '261207-14d',
            kich_thuoc: 1225756,
            luc: '2026-12-07T03:11:17+00:00',
            url: '/api/v5/video/tep?duong=thanh-pham%2F261207-14d%2Ffinal.mp4',
          },
        ]}
      />,
    );
    expect(html).toContain('<video');
    expect(html).toMatch(/playsinline=""/i); // iPhone Safari plays inside the page, not full screen
    expect(html).toContain('src="/api/v5/video/tep?duong=thanh-pham%2F261207-14d%2Ffinal.mp4"');
    expect(html).toContain('261207-14d');
    expect(html).toContain('Bản cuối');
    expect(html).toContain('1.2 MB');
    expect(renderToStaticMarkup(<VideoGalleryView videos={[]} />)).toContain('Chưa có video nào');
    expect(renderToStaticMarkup(<VideoGalleryView videos={null} />)).toContain('Chưa đọc được danh sách video');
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
