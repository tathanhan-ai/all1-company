// typescript ~5.9 / pixel-office/webview-ui/src/portal-v2/components/phieu/ThanhTienDo.tsx / Thanh tiến độ phần trăm
export function ThanhTienDo({ phanTram }: { phanTram: number }) {
  return (
    <div
      role='progressbar'
      aria-valuenow={phanTram}
      aria-valuemin={0}
      aria-valuemax={100}
      className='h-1.5 w-full overflow-hidden rounded-full bg-muted'
    >
      <div className='h-full bg-primary' style={{ width: `${phanTram}%` }} />
    </div>
  );
}
