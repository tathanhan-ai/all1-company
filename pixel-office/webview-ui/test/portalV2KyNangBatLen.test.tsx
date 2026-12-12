// typescript ~5.9 / pixel-office/webview-ui/test/portalV2KyNangBatLen.test.tsx / vitest
import type { SkillOverlayProposalItem } from '@v2/api/portalApi.js';
import { KyNangBatLen } from '@v2/features/approvals/CuaSoKyNang.js';
import { chonKyNangBatLen, ghiPhanQuyetKyNang, kyNangChoDuyet } from '@v2/features/approvals/kyNangBatLen.js';
import { docDeSau, ghiDeSau } from '@v2/lib/nhoDeSau.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';

const deXuat = (ma: string, status = 'pending') =>
  ({
    proposal_code: ma,
    skill_slug: 'goi-dang-da-kenh',
    proposed_bullet: 'Chỉ nêu 5 kênh đã có trong wiki',
    reason_evidence: 'Trượt chấm chéo vòng 1',
    source_task_codes: ['261212-06b'],
    before_markdown: '',
    status,
  }) as unknown as SkillOverlayProposalItem;
const chu = (html: string) => html.replace(/<!-- -->/g, '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');

describe('đề xuất chỉnh kỹ năng bật lên (12/12/2026)', () => {
  it('chỉ đề xuất đã trình chủ; nhường cửa sổ gấp; "Để sau" thì tới cái kế', () => {
    const cho = kyNangChoDuyet([deXuat('SKP-1', 'staged'), deXuat('SKP-2'), deXuat('SKP-3')]);
    expect(cho.map((p) => p.proposal_code)).toEqual(['SKP-2', 'SKP-3']);
    expect(chonKyNangBatLen(false, new Set(), cho)?.proposal_code).toBe('SKP-2');
    expect(chonKyNangBatLen(false, new Set(['SKP-2']), cho)?.proposal_code).toBe('SKP-3');
    expect(chonKyNangBatLen(true, new Set(), cho)).toBeNull();
  });

  it('cửa sổ có trước, sau, căn cứ và đủ nút', () => {
    const html = renderToStaticMarkup(
      <KyNangBatLen deXuat={deXuat('SKP-2')} thuTu={1} tong={2} onXong={vi.fn()} onDeSau={vi.fn()} onMoTaiLieu={vi.fn()} />,
    );
    for (const t of ['1/2', 'Trước khi chỉnh', 'Chỉ nêu 5 kênh', 'Trượt chấm chéo', '261212-06b', 'Duyệt', 'Bỏ đề xuất', 'Để sau', 'Mở kỹ năng']) {
      expect(chu(html)).toContain(t);
    }
  });

  it('gửi đúng phán quyết; lỗi thì có câu dễ hiểu', async () => {
    const goi: string[] = [];
    const tra = (status: number) =>
      (async (u: string, init?: RequestInit) => {
        goi.push(`${u} ${JSON.parse(String(init?.body)).action}`);
        return new Response(JSON.stringify({ detail: 'x' }), { status });
      }) as unknown as typeof fetch;
    expect(await ghiPhanQuyetKyNang('SKP-2', 'approve', tra(200))).toBe('');
    expect(goi[0]).toBe('/api/v4/skills/proposals/SKP-2/verdict approve');
    expect(await ghiPhanQuyetKyNang('SKP-2', 'reject', tra(502))).toContain('bấm lại');
  });

  it('nhớ "Để sau" ghi rồi đọc lại được', () => {
    const kho = new Map<string, string>();
    ghiDeSau('k', new Set(['a']), { setItem: (k, v) => void kho.set(k, v) });
    expect([...docDeSau('k', { getItem: (k) => kho.get(k) ?? null })]).toEqual(['a']);
  });
});
