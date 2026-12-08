// typescript ~5.9 / src/portal-v2/features/chu/KhoiBaiChoDuyet.tsx / Dải nhắc số bài chờ đồng ý trên các trang cũ

export function KhoiBaiChoDuyet({ soBai, onMo }: { soBai: number; onMo: () => void }) {
  return (
    <div
      data-testid="khoi-bai-cho-duyet"
      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-amber-500/60 bg-amber-500/10 px-4 py-3"
    >
      <p className="text-[16px] font-semibold">{`Bài đăng tuần này: ${soBai} chờ anh/chị đồng ý`}</p>
      <button
        type="button"
        onClick={onMo}
        className="min-h-12 rounded-xl border bg-card px-4 text-[16px] font-semibold"
      >
        Mở Tuần này
      </button>
    </div>
  );
}
