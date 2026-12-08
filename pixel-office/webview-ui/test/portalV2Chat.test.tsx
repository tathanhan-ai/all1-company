// typescript ~5.9 / pixel-office/webview-ui/test/portalV2Chat.test.tsx / vitest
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
import { nextConnectionState } from '@v2/features/chat/useChatThread.js';
import { IssueDetailView } from '@v2/features/issues/IssueDetailView.js';
import { issueTimeline } from '@v2/features/issues/issueTimeline.js';
import { AgentProperties } from '@v2/features/properties/AgentProperties.js';
import { IssueProperties } from '@v2/features/properties/IssueProperties.js';
import { taskClickMode } from '@v2/features/tasks/taskClickMode.js';
import { TasksPage } from '@v2/features/tasks/TasksPage.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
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

const TASK = {
  task_code: 'TSK-1',
  goal_title: 'G',
  title: 'Viết bài',
  assignee_slug: 'seo',
  assignee_name: 'SEO',
  reviewer_slug: 'qa',
  status: 'awaiting_ceo',
  requires_ceo_approval: 1,
};

const NOOP = () => undefined;

describe('issue detail and properties', () => {
  it('IssueDetailView renders document, timeline and the issue thread', () => {
    const html = renderToStaticMarkup(
      <IssueDetailView
        taskCode="TSK-1"
        initialPage={issuePage()}
        files={{ ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' }}
      />,
    );
    for (const t of ['issue-detail', 'issue-doc', 'Bài viết', 'issue-timeline-review-1', '9/10', 'chat-composer']) {
      expect(html).toContain(t);
    }
  });

  it('IssueProperties offers the owner actions and Chrome hand-off', () => {
    const render = (status: string) =>
      renderToStaticMarkup(
        <IssueProperties
          task={{ ...TASK, status }}
          issue={null}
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
      'Claude Desktop: Online',
      'issue-action-evidence',
      'issue-jump-desk-btn',
    ]) {
      expect(html).toContain(t);
    }
    expect(html).toMatch(/data-testid="issue-evidence-url"[^>]*disabled/);
    expect(render('awaiting_ops')).not.toMatch(/data-testid="issue-evidence-url"[^>]*disabled/);
  });

  it('a post ticket shows the Tuần này hint and keeps the verdict buttons, with no post approval', () => {
    const html = renderToStaticMarkup(
      <IssueProperties
        task={TASK}
        issue={null}
        desktopOnline={false}
        phieu={new Map([['TSK-1', 'BAI-1']])}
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

  it('issueTimeline lists delegation, self-check and each peer review', () => {
    const rows = issueTimeline(TASK, issuePage().issue);
    expect(rows.map((r) => r.testId)).toEqual([
      'issue-timeline-delegate',
      'issue-timeline-selfcheck',
      'issue-timeline-review-1',
    ]);
    expect(rows[2].text).toBe('Chấm chéo vòng 1: qa · 9/10 · Đạt');
    const bare = issueTimeline(TASK, null);
    expect(bare.map((r) => r.testId)).toEqual(['issue-timeline-delegate', 'issue-timeline-selfcheck']);
    expect(bare[1].text).toBe('Tự chấm: Chưa chấm');
  });

  it('IssueDetailView renders review rows from the issue prop alone (shell passes no initialPage)', () => {
    const html = renderToStaticMarkup(
      <IssueDetailView
        taskCode="TSK-1"
        task={TASK}
        issue={issuePage().issue}
        files={{ ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' }}
      />,
    );
    expect(html).toContain('issue-timeline-review-1');
  });

  it('disables the desk jump when nobody is assigned', () => {
    const html = renderToStaticMarkup(
      <IssueProperties
        task={{ ...TASK, assignee_slug: '' }}
        issue={null}
        desktopOnline
        onJumpToAgentDesk={NOOP}
        onOpenAgent={NOOP}
        onDone={NOOP}
      />,
    );
    expect(html).toMatch(/data-testid="issue-jump-desk-btn"[^>]*disabled/);
  });

  it('TasksPage still lists the ticket when the shell provides onOpenIssue', () => {
    const ctx = {
      v4State: { tasks: [{ ...TASK, task_code: 'CT-99' }], decisions: [], wiki_status: [] },
      skillProposals: [],
      skillsCatalog: [],
      pendingQuestions: [],
      onOpenIssue: NOOP,
      onNavigateSection: NOOP,
      onRefresh: NOOP,
      onNotifyCeoCommand: NOOP,
      onAnswerQuestion: NOOP,
    } as unknown as PortalV2Context;
    const html = renderToStaticMarkup(<TasksPage ctx={ctx} />);
    expect(html).toContain('CT-99');
  });

  it('taskClickMode picks the issue view only when the shell provides onOpenIssue', () => {
    expect(taskClickMode({ onOpenIssue: NOOP })).toBe('issue-view');
    expect(taskClickMode({})).toBe('modal');
  });
});
