// typescript ~5.9 / src/portal-v2/features/chu/KetQuaTab.tsx / Thẻ Kết quả: bản 1a chưa đo số, chỉ nói khi nào có
export function KetQuaTab() {
  return (
    <section className="rounded-xl border bg-card p-4" data-testid="chu-the-ket-qua">
      <h2 className="text-xl font-semibold">Kết quả</h2>
      <p className="mt-2">Kết quả có sau bài đầu tiên 3 ngày.</p>
      <p className="mt-2 text-[16px] text-muted-foreground">
        Em lấy số từ Facebook, chưa có số thì em chưa ghi gì.
      </p>
    </section>
  );
}
