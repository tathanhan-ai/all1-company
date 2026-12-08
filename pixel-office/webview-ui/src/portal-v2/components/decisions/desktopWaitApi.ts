// What still waits for the owner inside Claude Desktop (GET /api/v5/cho-chu): dialogs the web could not take,
// reported by the company hook's `Notification` handler and cleared when the chat moves on.

export const DESKTOP_WAIT_POLL_MS = 10000;

export interface DesktopWaitItem {
  session_id: string;
  loai: string;
  loai_ten: string;
  tieu_de: string;
  noi_dung: string;
  luc: string;
  vai: string;
  ten: string;
  local_id: string;
  /** claude:// link that opens the chat; works only in a browser on the machine running Claude Desktop. */
  link: string;
}

export async function fetchDesktopWaits(
  fetchImpl: typeof fetch = fetch,
): Promise<DesktopWaitItem[] | null> {
  try {
    const res = await fetchImpl('/api/v5/cho-chu');
    if (!res.ok) return null;
    const body = (await res.json()) as { ok?: boolean; cho?: DesktopWaitItem[] };
    return Array.isArray(body.cho) ? body.cho : null;
  } catch {
    return null;
  }
}
