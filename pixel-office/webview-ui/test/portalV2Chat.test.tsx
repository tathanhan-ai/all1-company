// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Chat.test.tsx / vitest
import fs from 'node:fs';
import path from 'node:path';

import type { PhieuDto } from '@v2/api/phieuApi.js';
import {
  type ChatMessage,
  type ChatPage,
  type ChatRunStatus,
  chatUrl,
  mergeChatMessages,
  parseSseChunk,
  sendChatMessage,
  sendErrorText,
} from '@v2/features/chat/chatApi.js';
import { composerKeyAction, laneForSend, nextLaneChoice } from '@v2/features/chat/chatComposer.js';
import { ChatThreadView } from '@v2/features/chat/ChatThreadView.js';
import { markReadDelay, nextConnectionState } from '@v2/features/chat/useChatThread.js';
import { dongHoatDong } from '@v2/features/issues/hoatDong.js';
import { IssueDetailView } from '@v2/features/issues/IssueDetailView.js';
import { AgentProperties } from '@v2/features/properties/AgentProperties.js';
import { IssueProperties } from '@v2/features/properties/IssueProperties.js';
import { rejectClick, verdictAllowed } from '@v2/features/properties/issueVerdict.js';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

function msg(id: number, content: string): ChatMessage {
  return {
    id,
    thread_key: 'agent:seo',
    sender_type: 'agent',
    sender_slug: 'seo',
    lane: 'cli_stream',
    kind: 'text',
    content,
    meta: {},
    created_at: '2026-12-08T00:00:00',
  };
}

describe('portal v2 chat api', () => {
  it('chatUrl encodes the thread key', () => {
    expect(chatUrl('agent:seo', 'messages', { after_id: 5, limit: undefined })).toBe(
      '/api/v5/chats/agent%3Aseo/messages?after_id=5',
    );
    expect(chatUrl('agent:seo', 'stop')).toBe('/api/v5/chats/agent%3Aseo/stop');
  });

  it('parseSseChunk handles partial and multi-line data', () => {
    const out = parseSseChunk('id: 3\nevent: tin\ndata: {"a":\ndata: 1}\n\n: ping\n\nevent: trang');
    expect(out.events).toEqual([{ event: 'tin', id: '3', data: '{"a":\n1}' }]);
    expect(out.rest).toBe('event: trang');
    const crlf = parseSseChunk('event: tin\r\ndata: x\r\n\r\n');
    expect(crlf.events).toEqual([{ event: 'tin', id: null, data: 'x' }]);
    expect(crlf.rest).toBe('');
  });

  it('mergeChatMessages dedupes and sorts', () => {
    const merged = mergeChatMessages([msg(2, 'cu'), msg(1, 'a')], [msg(3, 'c'), msg(2, 'moi')]);
    expect(merged.map((m) => m.id)).toEqual([1, 2, 3]);
    expect(merged[1].content).toBe('moi');
  });

  it('sendErrorText maps statuses', () => {
    expect(sendErrorText(409, 'x')).toBe('Luồng này đang chạy, bấm Dừng rồi gửi lại.');
    expect(sendErrorText(403, 'x')).toBe('Chỉ chủ shop gửi được: mở trang bằng link có mã.');
    expect(sendErrorText(0, '')).toBe('Không kết nối được máy chủ.');
    expect(sendErrorText(400, 'Nội dung trống')).toBe('Nội dung trống');
    expect(sendErrorText(500, '')).toBe('Gửi chưa được, thử lại sau.');
  });

  it('sendChatMessage normalizes NFC and posts lane', async () => {
    const calls: { url: string; body: string }[] = [];
    const fake = (async (url: string, init?: RequestInit) => {
      calls.push({ url, body: String(init?.body) });
      return new Response(JSON.stringify({ ok: true, message_id: 1 }), { status: 200 });
    }) as unknown as typeof fetch;
    const decomposed = 'Tiếng Việt'.normalize('NFD');
    const res = await sendChatMessage(
      'issue:T1',
      { content: decomposed, lane: 'desktop_chrome' },
      fake,
    );
    expect(res.ok).toBe(true);
    expect(calls[0].url).toBe('/api/v5/chats/issue%3AT1/send');
    const body = JSON.parse(calls[0].body);
    expect(body.content).toBe('Tiếng Việt'.normalize('NFC'));
    expect(body.content).not.toBe(decomposed);
    expect(body.lane).toBe('desktop_chrome');
  });

  it('parseSseChunk holds back a trailing lone CR', () => {
    const first = parseSseChunk('event: tin\ndata: x\r\n\r');
    expect(first.events).toEqual([]);
    const second = parseSseChunk(first.rest + '\n');
    expect(second.events).toEqual([{ event: 'tin', id: null, data: 'x' }]);
  });

  it('nextConnectionState maps events', () => {
    expect(nextConnectionState('offline', 'stream_data')).toBe('live');
    expect(nextConnectionState('live', 'poll_ok')).toBe('polling');
    expect(nextConnectionState('polling', 'poll_fail')).toBe('offline');
  });

  it('markReadDelay throttles mark-read to one GET per 5 s, with a trailing call', () => {
    expect(markReadDelay(null, 1000)).toBe(0);
    expect(markReadDelay(1000, 1000)).toBe(5000);
    expect(markReadDelay(1000, 3000)).toBe(3000);
    expect(markReadDelay(1000, 6000)).toBe(0);
    expect(markReadDelay(1000, 9000)).toBe(0);
    expect(markReadDelay(1000, 2000, 2000)).toBe(1000);
  });

  it('useChatThread marks the open thread read through the messages GET (limit 1)', () => {
    const src = fs.readFileSync(
      path.resolve(import.meta.dirname, '../src/portal-v2/features/chat/useChatThread.ts'),
      'utf8',
    );
    expect(src).toMatch(/fetchChatPage\(key, \{ afterId: lastId\(\), limit: 1 \}\)/);
    expect(src).toContain('markReadDelay(');
  });
});

function page(runStatus: ChatRunStatus): ChatPage {
  const base = msg(1, 'Chào anh');
  const thread = {
    thread_key: 'agent:seo',
    thread_type: 'agent' as const,
    role_slug: 'seo',
    task_code: null,
    title: 'SEO',
    active_lane: 'cli_stream' as const,
    run_status: runStatus,
    unread_count: 0,
    last_message_at: '2026-12-08T00:00:00',
    has_session: false,
  };
  return {
    ok: true,
    thread,
    has_more: false,
    issue: null,
    desktop_online: true,
    messages: [
      { ...base, id: 1, sender_type: 'owner', sender_slug: 'chu', content: 'Viết bài giúp em' },
      { ...base, id: 2, content: 'Em nhận việc' },
      { ...base, id: 3, sender_type: 'tool', kind: 'tool_use', content: 'Read file.md' },
      {
        ...base,
        id: 4,
        sender_type: 'system',
        kind: 'chrome_handoff',
        lane: 'desktop_chrome',
        content: 'Đã chuyển sang Chrome',
      },
      { ...base, id: 5, sender_type: 'system', kind: 'error', content: 'Lượt trước lỗi nặng' },
    ],
  };
}

describe('ChatThreadView', () => {
  it('renders every sender type and chrome handoff', () => {
    const html = renderToStaticMarkup(
      <ChatThreadView threadKey="agent:seo" initialPage={page('running')} />,
    );
    for (const id of [
      'chat-msg-owner',
      'chat-msg-agent',
      'chat-msg-tool',
      'chat-msg-chrome',
      'chat-msg-system',
      'chat-stop-btn',
      'chat-composer',
      'chat-lane-desktop',
      'chat-lane-cli',
      'chat-send-btn',
    ]) {
      expect(html).toContain(id);
    }
    expect(html).toContain('Làn 2 · Chrome');
    expect(html).toContain('Đang chạy');
  });

  it('hides stop when idle', () => {
    const html = renderToStaticMarkup(
      <ChatThreadView threadKey="agent:seo" initialPage={page('idle')} />,
    );
    expect(html).not.toContain('chat-stop-btn');
    expect(html).toContain('chat-composer');
  });
});

describe('AgentProperties', () => {
  it('shows desk jump and Claude Desktop state', () => {
    const html = renderToStaticMarkup(
      <AgentProperties
        roleSlug="seo"
        role={{
          slug: 'seo',
          display_name: 'SEO',
          tier: 'staff',
          department_name: 'Marketing',
          model: 'claude-opus-4-5',
          active: true,
          default_skills: ['viet-bai-seo'],
          visual_profile: { seat_uid: 'seat-1' },
        }}
        trust={{
          agent_slug: 'seo',
          display_name: 'SEO',
          block_name: 'Marketing',
          trust_level: 3,
          trust_label: 'Tin cậy',
          consecutive_pass_streak: 0,
          clean_days_streak: 0,
          total_done_tasks: 0,
          total_demotions: 0,
          peer_reviewer: 'qa',
        }}
        thread={page('idle').thread}
        desktopOnline={false}
        onJumpToAgentDesk={() => undefined}
      />,
    );
    for (const t of [
      'agent-properties',
      'Opus',
      'Chờ bật',
      'Lv.3',
      'agent-jump-desk-btn',
      'Xem bàn làm việc 2D/3D',
      'Marketing',
      'viet-bai-seo',
    ]) {
      expect(html).toContain(t);
    }
  });
});

describe('chat composer helpers', () => {
  it('lane choice has three states and toggles back to auto', () => {
    expect(nextLaneChoice('auto', 'cli_stream')).toBe('cli_stream');
    expect(nextLaneChoice('auto', 'desktop_chrome')).toBe('desktop_chrome');
    expect(nextLaneChoice('cli_stream', 'cli_stream')).toBe('auto');
    expect(nextLaneChoice('desktop_chrome', 'desktop_chrome')).toBe('auto');
    expect(nextLaneChoice('cli_stream', 'desktop_chrome')).toBe('desktop_chrome');
    expect(laneForSend('auto')).toBe('auto');
    expect(laneForSend('cli_stream')).toBe('cli_stream');
    expect(laneForSend('desktop_chrome')).toBe('desktop_chrome');
  });

  it('composerKeyAction sends, newlines, and ignores IME composition', () => {
    expect(composerKeyAction({ key: 'Enter', shiftKey: false })).toBe('send');
    expect(composerKeyAction({ key: 'Enter', shiftKey: true })).toBe('newline');
    expect(composerKeyAction({ key: 'Enter', shiftKey: false, isComposing: true })).toBe('none');
    expect(composerKeyAction({ key: 'Enter', shiftKey: false, keyCode: 229 })).toBe('none');
    expect(composerKeyAction({ key: 'a', shiftKey: false })).toBe('none');
  });

  it('shows auto hint and no pressed lane button by default', () => {
    const html = renderToStaticMarkup(
      <ChatThreadView threadKey="agent:seo" initialPage={page('idle')} />,
    );
    expect(html).toContain('Tự chọn làn');
    expect(html).not.toContain('aria-pressed="true"');
  });
});

function issuePage(): ChatPage {
  const base = page('idle');
  return {
    ...base,
    thread: { ...base.thread, thread_key: 'issue:TSK-1', thread_type: 'issue', task_code: 'TSK-1' },
    issue: {
      task_code: 'TSK-1',
      title: 'Viết bài',
      status: 'awaiting_ceo',
      assignee_slug: 'seo',
      draft_output: '## Bài viết\n\nNội dung',
      peer_reviews: [
        {
          reviewer_slug: 'qa',
          review_round: 1,
          total_score: 9,
          passed: 1,
          created_at: '2026-12-08T00:00:00',
        },
      ],
    },
  };
}

const NOOP = () => undefined;

function phieuCua(o: Partial<PhieuDto> = {}): PhieuDto {
  return {
    ma: 'TSK-1',
    tieu_de: 'Viết bài',
    mo_ta: '',
    trang_thai: 'in_review',
    nhan_trang_thai: 'Chờ xem lại',
    buoc_con: 'Chờ anh/chị duyệt',
    bi_tra_ve: false,
    trang_thai_goc: 'awaiting_ceo',
    uu_tien: 'medium',
    nhan_uu_tien: 'Vừa',
    nguoi_nhan: 'seo',
    ten_nguoi_nhan: 'SEO',
    nguoi_cham: 'qa',
    ten_nguoi_cham: 'QA',
    nguoi_tao: 'chu',
    du_an_id: null,
    muc_tieu_id: null,
    phieu_cha: null,
    chan_boi: null,
    loai_phieu: 'task',
    loai_viec: null,
    lan_do: true,
    decision_id: null,
    han: '',
    ngan_sach: 0,
    diem_tu_cham: null,
    diem_cham_cheo: null,
    vong_cham: 0,
    link_van_hanh: null,
    tao_luc: null,
    bat_dau_luc: null,
    xong_luc: null,
    cap_nhat_luc: null,
    so_binh_luan: 0,
    so_viec_con: 0,
    dang_chay: false,
    ...o,
  };
}

const CHUNG = { ma: 'TSK-1', roster: [], duAn: [], mucTieu: [], onOpenIssue: NOOP };

describe('issue detail and properties', () => {
  it('IssueDetailView renders document, activity and the issue thread tab', () => {
    const props = {
      ma: 'TSK-1',
      phieu: null,
      viecCon: [],
      issue: issuePage().issue,
      binhLuan: [],
      hoatDong: [],
      luotChay: [],
      files: { ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' },
      tenVai: (s: string) => s,
      onOpenIssue: NOOP,
      onThemViecCon: NOOP,
      onGuiBinhLuan: async () => ({ ok: true, cau: '' }),
    };
    const html = renderToStaticMarkup(<IssueDetailView {...props} theMacDinh="hoat_dong" />);
    for (const t of ['issue-detail', 'issue-doc', 'Bài viết', 'Chấm chéo vòng 1: qa · 9/10 · Đạt']) {
      expect(html).toContain(t);
    }
    const chat = renderToStaticMarkup(<IssueDetailView {...props} theMacDinh="tro_chuyen" />);
    expect(chat).toContain('chat-composer');
  });

  it('IssueProperties offers the owner actions and Chrome hand-off', () => {
    const render = (status: string) =>
      renderToStaticMarkup(
        <IssueProperties
          {...CHUNG}
          phieu={phieuCua({ trang_thai_goc: status })}
          desktopOnline
          onJumpToAgentDesk={NOOP}
          onOpenAgent={NOOP}
          onDone={NOOP}
        />,
      );
    const html = render('awaiting_ceo');
    for (const t of [
      'issue-action-approve',
      'issue-action-revise',
      'issue-action-reject',
      'issue-action-chrome',
      'Giao Claude Desktop đăng qua Chrome',
      'Claude Desktop: Đang mở',
      'issue-action-evidence',
      'issue-jump-desk-btn',
    ]) {
      expect(html).toContain(t);
    }
    expect(html).toMatch(/data-testid="issue-evidence-url"[^>]*disabled/);
    expect(render('awaiting_ops')).not.toMatch(/data-testid="issue-evidence-url"[^>]*disabled/);
  });

  it('verdictAllowed only opens the buttons when the ticket awaits the owner', () => {
    expect(verdictAllowed('awaiting_ceo')).toBe(true);
    expect(verdictAllowed('review')).toBe(true);
    expect(verdictAllowed(' AWAITING_CEO ')).toBe(true);
    for (const s of ['in_progress', 'pending', 'done', 'awaiting_ops', 'needs_revision', 'blocked', '']) {
      expect(verdictAllowed(s)).toBe(false);
    }
    expect(verdictAllowed(null)).toBe(false);
    expect(verdictAllowed(undefined)).toBe(false);
  });

  it('rejectClick needs two clicks before sending', () => {
    expect(rejectClick(false)).toEqual({ armed: true, send: false });
    expect(rejectClick(true)).toEqual({ armed: false, send: true });
  });

  it('a ticket not awaiting the owner renders the verdict buttons disabled with a hint', () => {
    const render = (status: string) =>
      renderToStaticMarkup(
        <IssueProperties
          {...CHUNG}
          phieu={phieuCua({ trang_thai_goc: status })}
          desktopOnline
          onJumpToAgentDesk={NOOP}
          onOpenAgent={NOOP}
          onDone={NOOP}
        />,
      );
    const idle = render('in_progress');
    for (const t of ['issue-action-approve', 'issue-action-revise', 'issue-action-reject']) {
      expect(idle).toMatch(new RegExp(`data-testid="${t}"[^>]*disabled`));
    }
    expect(idle).toContain('Phiếu chưa ở bước chờ chủ duyệt');
    expect(idle).not.toContain('issue-action-reject-confirm');
    const waiting = render('awaiting_ceo');
    for (const t of ['issue-action-approve', 'issue-action-revise', 'issue-action-reject']) {
      expect(waiting).not.toMatch(new RegExp(`data-testid="${t}"[^>]*disabled`));
    }
    expect(waiting).not.toContain('Phiếu chưa ở bước chờ chủ duyệt');
    expect(waiting).not.toContain('issue-action-reject-confirm');
    expect(waiting).not.toContain('Bấm lần nữa để bác bỏ');
  });

  it('IssueProperties uses an inline two-step reject, never window.confirm', () => {
    const src = fs.readFileSync(
      path.resolve(import.meta.dirname, '../src/portal-v2/features/properties/NutPhanQuyet.tsx'),
      'utf8',
    );
    expect(src).toContain('-action-reject-confirm');
    expect(src).toContain('Bấm lần nữa để bác bỏ');
    expect(src).toContain('rejectClick(');
    expect(src).not.toMatch(/\bconfirm\(/);
  });

  it('shows the ticket decision id row only when the ticket has one', () => {
    const render = (decision_id: string | null) =>
      renderToStaticMarkup(
        <IssueProperties
          {...CHUNG}
          phieu={phieuCua({ decision_id })}
          desktopOnline
          onJumpToAgentDesk={NOOP}
          onOpenAgent={NOOP}
          onDone={NOOP}
        />,
      );
    const withId = render('D-7');
    expect(withId).toContain('Mã quyết định');
    expect(withId).toMatch(/data-testid="issue-decision-id"[^>]*>D-7</);
    expect(render(null)).not.toContain('Mã quyết định');
    const fromIssue = renderToStaticMarkup(
      <IssueProperties
        {...CHUNG}
        phieu={phieuCua({ decision_id: 'RED-TSK-1' })}
        desktopOnline
        onJumpToAgentDesk={NOOP}
        onOpenAgent={NOOP}
        onDone={NOOP}
      />,
    );
    expect(fromIssue).toMatch(/data-testid="issue-decision-id"[^>]*>RED-TSK-1</);
  });

  it('a post ticket shows the Tuần này hint and keeps the verdict buttons, with no post approval', () => {
    const html = renderToStaticMarkup(
      <IssueProperties
        {...CHUNG}
        phieu={phieuCua()}
        desktopOnline={false}
        phieuCoBai={new Map([['TSK-1', 'BAI-1']])}
        onOpenTuanNay={NOOP}
        onJumpToAgentDesk={NOOP}
        onOpenAgent={NOOP}
        onDone={NOOP}
      />,
    );
    expect(html).toContain('Có bài đăng: xem ở Tuần này');
    for (const t of ['issue-action-approve', 'issue-action-revise', 'issue-action-reject']) {
      expect(html).toContain(t);
    }
    expect(html).not.toMatch(/duyệt bài|duyet-bai|approve-post|chu\/bai/i);
  });

  it('dongHoatDong lists each peer review under the reviewer name', () => {
    const rows = dongHoatDong([], issuePage().issue, [], (slug) => slug);
    expect(rows.map((r) => r.chu)).toEqual(['Chấm chéo vòng 1: qa · 9/10 · Đạt']);
    expect(dongHoatDong([], null, [], (slug) => slug)).toEqual([]);
  });

  it('dongHoatDong keeps keys unique when two reviews share a round', () => {
    const base = issuePage().issue!;
    const review = base.peer_reviews[0];
    const rows = dongHoatDong(
      [],
      {
        ...base,
        peer_reviews: [
          review,
          { ...review, reviewer_slug: 'seo-lead', total_score: 7, passed: 0 },
          { ...review, review_round: 2 },
        ],
      },
      [],
      (slug) => slug,
    );
    expect(new Set(rows.map((r) => r.khoa)).size).toBe(3);
    expect(rows[1].chu).toBe('Chấm chéo vòng 1: seo-lead · 7/10 · Chưa đạt');
  });

  it('IssueDetailView renders review rows from the issue prop alone (shell passes no initialPage)', () => {
    const html = renderToStaticMarkup(
      <IssueDetailView
        ma="TSK-1"
        phieu={null}
        viecCon={[]}
        issue={issuePage().issue}
        binhLuan={null}
        hoatDong={null}
        luotChay={null}
        files={{ ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' }}
        tenVai={(s) => s}
        theMacDinh="hoat_dong"
        onOpenIssue={NOOP}
        onThemViecCon={NOOP}
        onGuiBinhLuan={async () => ({ ok: true, cau: '' })}
      />,
    );
    expect(html).toContain('Chấm chéo vòng 1');
  });

  it('disables the desk jump when nobody is assigned', () => {
    const html = renderToStaticMarkup(
      <IssueProperties
        {...CHUNG}
        phieu={phieuCua({ nguoi_nhan: '', ten_nguoi_nhan: '' })}
        desktopOnline
        onJumpToAgentDesk={NOOP}
        onOpenAgent={NOOP}
        onDone={NOOP}
      />,
    );
    expect(html).toMatch(/data-testid="issue-jump-desk-btn"[^>]*disabled/);
  });
});
