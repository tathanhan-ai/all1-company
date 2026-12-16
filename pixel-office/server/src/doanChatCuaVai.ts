/**
 * Mỗi nhân sự một nhân vật trên bản đồ văn phòng.
 *
 * Công ty mở sẵn mỗi vai một đoạn chat Claude, kể cả vai chưa bật. Máy chủ theo dõi từng đoạn chat để biết ai đang
 * làm, nhưng vẽ mỗi đoạn chat thành một người thì đội 8 người hiện 25 nhân vật (16/12/2026). Khi văn phòng đã có đội
 * hình, đoạn chat không thành nhân vật riêng: hoạt động của nó chuyển sang nhân vật của vai ghi trong sổ phiên
 * (`ops/so-phien.md`, đọc qua Python Core). Đoạn chat không thuộc vai đang bật thì không hiện.
 *
 * Chỉ đổi tin gửi xuống trình duyệt. Việc theo dõi đoạn chat ở máy chủ giữ nguyên.
 */
import type { AgentStateStore } from './agentStateStore.js';
import { isVirtualVnStaffAgent, resolveLiveAgentIdBySlug } from './vnOfficeBridge.js';

type Tin = Record<string, unknown>;

const NHIP_DOC_SO_PHIEN_MS = 10_000;
const CHO_PYTHON_MS = 1_500;

/** Tin nói đoạn chat đang làm gì: chuyển được sang nhân vật của vai. */
const TIN_HOAT_DONG: ReadonlySet<string> = new Set([
  'agentStatus',
  'agentToolStart',
  'agentToolDone',
  'agentToolPermission',
  'agentToolPermissionClear',
  'agentToolsClear',
  'agentContextUsage',
]);

/** Tin chỉ để vẽ hoặc đặt tên cho nhân vật của chính đoạn chat đó. */
const TIN_NHAN_VAT: ReadonlySet<string> = new Set([
  'agentCreated',
  'agentTeamInfo',
  'subagentToolStart',
  'subagentToolDone',
  'subagentClear',
]);

interface NutCay {
  vai?: unknown;
  ma_phien?: unknown;
  children?: unknown;
}

export function docBangPhienVai(cay: unknown): Map<string, string> {
  const bang = new Map<string, string>();
  const duyet = (nut: unknown): void => {
    if (!Array.isArray(nut)) return;
    for (const n of nut as NutCay[]) {
      if (!n || typeof n !== 'object') continue;
      if (typeof n.ma_phien === 'string' && n.ma_phien && typeof n.vai === 'string' && n.vai) {
        bang.set(n.ma_phien, n.vai);
      }
      duyet(n.children);
    }
  };
  duyet(cay);
  return bang;
}

export class DoanChatCuaVai {
  private bang = new Map<string, string>();
  /** Đoạn chat đã chuyển hoạt động cho một vai, để lúc nó đóng giữa chừng thì nhân vật của vai không đứng mãi ở “đang làm”. */
  private readonly phienDaChieu = new Map<number, string>();

  constructor(private readonly store: AgentStateStore) {}

  datBang(bang: Map<string, string>): void {
    const cu = this.bang;
    this.bang = bang;
    for (const [id, agent] of this.store) {
      // Đoạn chat đang làm dở lúc mới biết vai: báo lại để nhân vật của vai sáng ngay, không đợi công cụ kế tiếp.
      if (
        agent.isExternal &&
        agent.turnActive &&
        !agent.isWaiting &&
        bang.get(agent.sessionId) !== cu.get(agent.sessionId)
      ) {
        this.store.broadcast({ type: 'agentStatus', id, status: 'active' });
      }
    }
  }

  async docSoPhien(pythonBaseUrl: string): Promise<void> {
    try {
      const res = await fetch(`${pythonBaseUrl}/api/v5/cay-phien`, {
        signal: AbortSignal.timeout(CHO_PYTHON_MS),
      });
      if (!res.ok) return;
      const tra = (await res.json()) as { cay?: unknown };
      if (Array.isArray(tra.cay)) this.datBang(docBangPhienVai(tra.cay));
    } catch {
      // Python Core chưa lên: giữ bảng cũ, lần sau đọc lại.
    }
  }

  batDau(pythonBaseUrl: string): () => void {
    void this.docSoPhien(pythonBaseUrl);
    const hen = setInterval(() => void this.docSoPhien(pythonBaseUrl), NHIP_DOC_SO_PHIEN_MS);
    hen.unref();
    return () => clearInterval(hen);
  }

  private coDoiHinh(): boolean {
    for (const agent of this.store.values()) {
      if (isVirtualVnStaffAgent(agent)) return true;
    }
    return false;
  }

  /** Tin sẽ gửi xuống trình duyệt, hoặc `null` khi tin chỉ thuộc về một đoạn chat không hiện. */
  chieu(tin: Tin): Tin | null {
    const loai = String(tin.type);
    if (loai === 'existingAgents') return this.chieuDanhSach(tin);
    if (typeof tin.id !== 'number') return tin;
    if (loai === 'agentClosed') return this.chieuDong(tin, tin.id);
    const hoatDong = TIN_HOAT_DONG.has(loai) || loai === 'subagentToolPermission';
    if (!hoatDong && !TIN_NHAN_VAT.has(loai)) return tin;
    const agent = this.store.get(tin.id);
    if (!agent?.isExternal || !this.coDoiHinh()) return tin;
    if (!hoatDong) return null;

    const id = this.nhanVatCuaPhien(agent.sessionId);
    if (id === null) return null;
    this.phienDaChieu.set(tin.id, agent.sessionId);
    // Trợ lý con không có nhân vật riêng, nên việc nó chờ cấp quyền hiện ở chính nhân vật của vai.
    if (loai === 'subagentToolPermission') return { type: 'agentToolPermission', id };
    if (loai === 'agentToolStart') return { ...tin, id, isTeammateSpawn: true };
    return { ...tin, id };
  }

  private nhanVatCuaPhien(sessionId: string): number | null {
    const vai = this.bang.get(sessionId);
    return vai === undefined ? null : resolveLiveAgentIdBySlug(this.store, vai);
  }

  private chieuDong(tin: Tin, idDong: number): Tin {
    const phien = this.phienDaChieu.get(idDong);
    const id = phien === undefined ? null : this.nhanVatCuaPhien(phien);
    return id === null ? tin : { type: 'agentStatus', id, status: 'waiting' };
  }

  private chieuDanhSach(tin: Tin): Tin {
    if (!Array.isArray(tin.agents) || !this.coDoiHinh()) return tin;
    const agents = (tin.agents as number[]).filter((id) => !this.store.get(id)?.isExternal);
    const giu = new Set(agents.map(String));
    const loc = (o: unknown): Tin =>
      Object.fromEntries(Object.entries((o ?? {}) as Tin).filter(([id]) => giu.has(id)));
    return {
      ...tin,
      agents,
      agentMeta: loc(tin.agentMeta),
      directoryNames: loc(tin.directoryNames),
      externalAgents: loc(tin.externalAgents),
    };
  }
}
