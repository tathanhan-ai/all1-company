// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/OrgChart.tsx@e77fbbee
// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/features/org/SoDoToChucPage.tsx / Sơ đồ tổ chức kiểu Paperclip
import { cn } from '@v2/lib/utils.js';
import { Bot } from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { OrgChartControls } from '../../components/org-chart/OrgChartControls.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs.js';
import type { PortalV2Context } from '../../PortalV2App.js';
import { chamTrangThai, NHAN_TRANG_THAI_NHAN_SU } from '../agents/nhanSu.js';
import { WorkforcePage } from '../workforce/WorkforcePage.js';
import { cayTuNhanSu, chanClickSauKeo, duongNoiSoDo, laKeoThat, vuaKhung, xepSoDo, zoomKep } from './soDoLayout.js';

export type TheSoDo = 'so_do' | 'luong' | 'them_vai';

function theMacDinhCuaSoDo(
  theMacDinh: TheSoDo | null | undefined,
  dispatchedSlugs: ReadonlySet<string> | null | undefined,
): 'so_do' | 'luong' {
  if (theMacDinh === 'them_vai' || theMacDinh === 'luong') return 'luong';
  if (theMacDinh === 'so_do') return 'so_do';
  return dispatchedSlugs && dispatchedSlugs.size > 0 ? 'luong' : 'so_do';
}

const NGUONG_KEO = 4;

function SoDoCanvas({ ctx }: { ctx: PortalV2Context }) {
  const nhanSu = useMemo(() => ctx.nhanSu ?? [], [ctx.nhanSu]);
  const cay = useMemo(() => cayTuNhanSu(nhanSu), [nhanSu]);
  const bo = useMemo(() => xepSoDo(cay), [cay]);
  const duong = useMemo(() => duongNoiSoDo(cay, bo.nut), [cay, bo.nut]);
  const nhan = useMemo(() => new Map(nhanSu.map((n) => [n.slug, n])), [nhanSu]);
  const khungRef = useRef<HTMLDivElement | null>(null);
  // Khung chỉ có khi đã có nhân sự: giữ phần tử trong state để bộ nghe cuộn gắn đúng lúc khung xuất hiện.
  const [khung, setKhung] = useState<HTMLDivElement | null>(null);
  const datKhung = useCallback((el: HTMLDivElement | null) => {
    khungRef.current = el;
    setKhung(el);
  }, []);
  const vuaKeo = useRef(false);
  const [may, setMay] = useState({ zoom: 1, x: 0, y: 0 });
  const keo = useRef<{ id: number; px: number; py: number; x: number; y: number; da: boolean } | null>(null);
  const vuaDaChay = useRef(false);

  const vua = useCallback(() => {
    const el = khungRef.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    setMay(vuaKhung(bo, { rong: r.width, cao: r.height }));
  }, [bo]);

  useEffect(() => {
    if (vuaDaChay.current || !bo.nut.length) return;
    vuaDaChay.current = true;
    vua();
  }, [bo, vua]);

  const phongThu = useCallback((heSo: number, tam?: { x: number; y: number }) => {
    setMay((m) => {
      const zoom = zoomKep(m.zoom * heSo);
      const el = khungRef.current;
      const r = el?.getBoundingClientRect();
      const cx = tam ? tam.x : (r?.width ?? 0) / 2;
      const cy = tam ? tam.y : (r?.height ?? 0) / 2;
      const ti = zoom / m.zoom;
      return { zoom, x: cx - (cx - m.x) * ti, y: cy - (cy - m.y) * ti };
    });
  }, []);

  // Cuộn chuột để phóng: gắn tay vì React gắn wheel ở chế độ thụ động, không chặn được cuộn trang.
  useEffect(() => {
    const el = khung;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const r = el.getBoundingClientRect();
      phongThu(e.deltaY < 0 ? 1.1 : 1 / 1.1, { x: e.clientX - r.left, y: e.clientY - r.top });
    };
    el.addEventListener('wheel', onWheel, { passive: false });
    return () => el.removeEventListener('wheel', onWheel);
  }, [khung, phongThu]);

  const viTri = new Map(bo.nut.map((n) => [n.slug, n]));

  return (
    <div className='space-y-2' data-testid='so-do-to-chuc'>
      <div className='flex items-center justify-between gap-2'>
        <p className='text-xs text-muted-foreground'>Kéo để di chuyển, cuộn chuột để phóng to hoặc thu nhỏ.</p>
        <OrgChartControls
          onPhongTo={() => phongThu(1.2)}
          onThuNho={() => phongThu(1 / 1.2)}
          onVuaKhung={vua}
        />
      </div>
      {bo.nut.length === 0 ? (
        <p className='rounded-lg border border-dashed px-3 py-10 text-center text-sm text-muted-foreground'>
          Chưa có nhân sự AI nào đang bật.
        </p>
      ) : (
        <div
          ref={datKhung}
          data-testid='so-do-khung'
          className='relative h-[min(70vh,640px)] w-full cursor-grab touch-none select-none overflow-hidden rounded-lg border border-border bg-muted/20 active:cursor-grabbing'
          onPointerDown={(e) => {
            if (e.button !== 0) return;
            vuaKeo.current = false;
            keo.current = { id: e.pointerId, px: e.clientX, py: e.clientY, x: may.x, y: may.y, da: false };
          }}
          onPointerMove={(e) => {
            const k = keo.current;
            if (!k || k.id !== e.pointerId) return;
            const dx = e.clientX - k.px;
            const dy = e.clientY - k.py;
            if (!k.da && !laKeoThat(dx, dy, NGUONG_KEO)) return;
            if (!k.da) {
              k.da = true;
              e.currentTarget.setPointerCapture(e.pointerId);
            }
            setMay((m) => ({ ...m, x: k.x + dx, y: k.y + dy }));
          }}
          onPointerUp={(e) => {
            const k = keo.current;
            keo.current = null;
            vuaKeo.current = k?.da === true;
            if (k?.da && e.currentTarget.hasPointerCapture(e.pointerId)) {
              e.currentTarget.releasePointerCapture(e.pointerId);
            }
          }}
          onPointerCancel={() => {
            keo.current = null;
          }}
          onClickCapture={(e) => {
            // Vừa kéo xong thì không tính là bấm vào thẻ.
            const chan = chanClickSauKeo(vuaKeo.current);
            vuaKeo.current = false;
            if (chan) {
              e.stopPropagation();
              e.preventDefault();
            }
          }}
        >
          <div
            className='absolute left-0 top-0 origin-top-left'
            style={{
              width: bo.rong,
              height: bo.cao,
              transform: `translate(${may.x}px, ${may.y}px) scale(${may.zoom})`,
            }}
          >
            <svg className='pointer-events-none absolute inset-0' width={bo.rong} height={bo.cao} aria-hidden='true'>
              {duong.map((d) => (
                <path
                  key={`${d.cha}>${d.con}`}
                  d={d.d}
                  fill='none'
                  className='stroke-border'
                  strokeWidth={1.5}
                />
              ))}
            </svg>
            {cay.length > 0 &&
              Array.from(viTri.values()).map((v) => {
                const n = nhan.get(v.slug);
                if (!n) return null;
                return (
                  <button
                    key={v.slug}
                    type='button'
                    data-testid={`org-card-${v.slug}`}
                    onClick={() => ctx.onOpenAgentChat?.(v.slug)}
                    className='absolute flex items-center gap-2 rounded-lg border border-border bg-card px-3 text-left shadow-sm transition-colors hover:bg-accent/50'
                    style={{ left: v.x, top: v.y, width: v.rong, height: v.cao }}
                    title={`${n.ten}: ${NHAN_TRANG_THAI_NHAN_SU[n.trang_thai]}`}
                  >
                    <span className='relative flex size-9 shrink-0 items-center justify-center rounded-full bg-muted'>
                      <Bot className='size-4 text-muted-foreground' aria-hidden='true' />
                      <span
                        data-testid={`org-dot-${v.slug}`}
                        className={cn(
                          'absolute -bottom-0.5 -right-0.5 size-2.5 rounded-full ring-2 ring-card',
                          chamTrangThai(n.trang_thai),
                        )}
                        aria-hidden='true'
                      />
                    </span>
                    <span className='min-w-0'>
                      <span className='block truncate text-sm font-medium'>{n.ten}</span>
                      <span className='block truncate text-xs text-muted-foreground'>{n.chuc_danh}</span>
                    </span>
                  </button>
                );
              })}
          </div>
        </div>
      )}
    </div>
  );
}

export function SoDoToChucPage({ ctx, theMacDinh }: { ctx: PortalV2Context; theMacDinh?: TheSoDo | null }) {
  const the = theMacDinhCuaSoDo(theMacDinh, ctx.dispatchedSlugs);
  return (
    <Tabs defaultValue={the} className='space-y-3' data-testid='so-do-to-chuc-page'>
      <TabsList>
        <TabsTrigger value='so_do' className='text-xs'>
          Sơ đồ
        </TabsTrigger>
        <TabsTrigger value='luong' className='text-xs'>
          Luồng giao việc
        </TabsTrigger>
      </TabsList>
      <TabsContent value='so_do'>
        <SoDoCanvas ctx={ctx} />
      </TabsContent>
      <TabsContent value='luong'>
        {theMacDinh === 'them_vai' ? (
          <WorkforcePage ctx={ctx} defaultTab='roster_table' />
        ) : (
          <WorkforcePage ctx={ctx} />
        )}
      </TabsContent>
    </Tabs>
  );
}
