// typescript ~5.9 / pixel-office/webview-ui/test/portalV2CeoChat.test.tsx / vitest
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  CEO_SEND_API,
  type CeoChatItem,
  chatQuery,
  cleanSystemText,
  mergeChatItems,
  outboxPollFloor,
} from '@v2/components/ceo-chat/ceoChatApi.js';
import { CeoChatMessage } from '@v2/components/ceo-chat/CeoChatPanel.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(__dirname, '../src/portal-v2');

function item(partial: Partial<CeoChatItem> & Pick<CeoChatItem, 'khoa' | 'luc'>): CeoChatItem {
  const [side, id] = partial.khoa.split(':');
  return {
    nguon: side === 'r' ? 'ceo' : 'chu',
    id: Number(id),
    loai: side === 'r' ? 'tra_loi' : 'web_chi_dao',
    noi_dung: partial.khoa,
    inbox_id: null,
    da_nhan_luc: null,
    ...partial,
  };
}

describe('Owner ↔ CEO conversation (docs/24)', () => {
  it('merges pages by key, newer copy wins, ordered by real time across both tables', () => {
    const a = item({ khoa: 'o:1', luc: '2026-12-06T10:00:00+00:00' });
    const b = item({ khoa: 'r:1', luc: '2026-12-06T10:00:30Z' });
    const c = item({ khoa: 'o:2', luc: '2026-12-06T10:01:00+00:00' });
    const sameSecondReply = item({ khoa: 'r:2', luc: '2026-12-06T10:01:00Z' });
    const merged = mergeChatItems([c, a], [sameSecondReply, b]);
    expect(merged.map((m) => m.khoa)).toEqual(['o:1', 'r:1', 'o:2', 'r:2']);

    const delivered = { ...a, da_nhan_luc: '2026-12-06T10:00:05+00:00' };
    const again = mergeChatItems(merged, [delivered]);
    expect(again).toHaveLength(4);
    expect(again[0].da_nhan_luc).toBe('2026-12-06T10:00:05+00:00');
  });

  it('polls from the oldest message the CEO has not received yet', () => {
    const items = [
      item({ khoa: 'o:5', luc: '2026-12-06T10:00:00Z', da_nhan_luc: '2026-12-06T10:00:01Z' }),
      item({ khoa: 'o:7', luc: '2026-12-06T10:01:00Z' }),
      item({ khoa: 'o:9', luc: '2026-12-06T10:02:00Z' }),
      item({ khoa: 'o:8', luc: '2026-12-06T10:01:30Z', nguon: 'he_thong' }),
    ];
    expect(outboxPollFloor(items, 9)).toBe(6);
    expect(outboxPollFloor([items[0]], 9)).toBe(9);
  });

  it('builds cursor queries without empty values', () => {
    expect(chatQuery({})).toBe('/api/v5/truc-ban/hoi-thoai');
    expect(chatQuery({ truoc_o: 12, truoc_r: null, gioi_han: 30 })).toBe('/api/v5/truc-ban/hoi-thoai?truoc_o=12&gioi_han=30');
  });

  it('strips the CEO-side wrappers from system lines', () => {
    expect(cleanSystemText('[WEB-CRM] Trang wiki `san-pham.md` đã được chủ DUYỆT')).toBe(
      'Trang wiki `san-pham.md` đã được chủ DUYỆT',
    );
  });

  it('renders owner, CEO and system messages with their status', () => {
    const now = new Date('2026-12-06T12:00:00Z');
    const waiting = renderToStaticMarkup(
      <CeoChatMessage item={item({ khoa: 'o:1', luc: '2026-12-06T10:00:00Z', noi_dung: 'Báo cáo hôm nay cho tôi' })} now={now} />,
    );
    expect(waiting).toContain('data-testid="ceo-chat-msg-owner"');
    expect(waiting).toContain('Báo cáo hôm nay cho tôi');
    expect(waiting).toContain('Đang chờ CEO nhận');

    const received = renderToStaticMarkup(
      <CeoChatMessage
        item={item({ khoa: 'o:2', luc: '2026-12-06T10:00:00Z', da_nhan_luc: '2026-12-06T10:00:04Z' })}
        now={now}
      />,
    );
    expect(received).toContain('CEO đã nhận lúc');

    const reply = renderToStaticMarkup(
      <CeoChatMessage item={item({ khoa: 'r:3', luc: '2026-12-06T10:01:00Z', loai: 'hoan_tat', noi_dung: 'Xong' })} now={now} />,
    );
    expect(reply).toContain('data-testid="ceo-chat-msg-ceo"');
    expect(reply).toContain('Hoàn tất');

    const system = renderToStaticMarkup(
      <CeoChatMessage
        item={item({ khoa: 'o:4', luc: '2026-12-06T10:02:00Z', nguon: 'he_thong', loai: 'wiki_approved', noi_dung: '[WEB-CRM] Trang wiki đã duyệt' })}
        now={now}
      />,
    );
    expect(system).toContain('data-testid="ceo-chat-msg-system"');
    expect(system).toContain('Duyệt wiki');
    expect(system).not.toContain('[WEB-CRM]');
  });

  it('sends directives to the Trực ban queue, never to the old 6-pattern quick command', () => {
    expect(CEO_SEND_API).toBe('/api/v5/truc-ban/lenh');
    // 10/12/2026: khung trò chuyện CEO nằm ở thẻ Trò chuyện của CEO (Nhắn CEO), không còn ở Tổng quan.
    const agent = fs.readFileSync(path.join(SRC, 'features/agents/AgentPage.tsx'), 'utf8');
    expect(agent).not.toContain('/api/v4/commands/quick');
    expect(agent).toContain('<CeoChatPanel onOpenApprovals=');
    expect(fs.existsSync(path.join(SRC, 'features/overview/OverviewPage.tsx'))).toBe(false);
    const api = fs.readFileSync(path.join(SRC, 'components/ceo-chat/ceoChatApi.ts'), 'utf8');
    expect(api).toContain("loai: 'chi_dao'");
  });
});
