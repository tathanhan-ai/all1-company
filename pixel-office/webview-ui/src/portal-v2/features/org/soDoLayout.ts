// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/pages/org-chart/layout.ts@e77fbbee
// Luật thuần của sơ đồ tổ chức: dựng cây từ danh sách nhân sự, xếp ba bậc thẻ cố định, nối cha con.
import type { NhanSu } from '../../api/phieuApi.js';

export interface NutSoDo {
  slug: string;
  ten: string;
  chucDanh: string;
  trangThai: NhanSu['trang_thai'];
  con: NutSoDo[];
}

export interface ViTri {
  slug: string;
  x: number;
  y: number;
  rong: number;
  cao: number;
}

export interface DuongNoi {
  cha: string;
  con: string;
  d: string;
}

/** Gốc là người không báo cho ai hoặc báo cho slug không có; vòng lặp bị cắt ở chỗ thấy lại. */
export function cayTuNhanSu(ds: readonly NhanSu[]): NutSoDo[] {
  const theoSlug = new Map<string, NhanSu>();
  for (const n of ds) if (!theoSlug.has(n.slug)) theoSlug.set(n.slug, n);
  const conCua = new Map<string, NhanSu[]>();
  const goc: NhanSu[] = [];
  for (const n of theoSlug.values()) {
    const cha = n.bao_cao_cho;
    if (!cha || cha === n.slug || !theoSlug.has(cha)) {
      goc.push(n);
    } else {
      const ls = conCua.get(cha) ?? [];
      ls.push(n);
      conCua.set(cha, ls);
    }
  }
  const daThay = new Set<string>();
  const dung = (n: NhanSu): NutSoDo => {
    daThay.add(n.slug);
    const con = (conCua.get(n.slug) ?? []).filter((c) => !daThay.has(c.slug)).map(dung);
    return { slug: n.slug, ten: n.ten, chucDanh: n.chuc_danh, trangThai: n.trang_thai, con };
  };
  const cay = goc.filter((g) => !daThay.has(g.slug)).map(dung);
  // Vòng khép kín không có gốc nào: lấy người đầu vòng làm gốc để ai cũng xuất hiện đúng một lần.
  for (const n of theoSlug.values()) {
    if (!daThay.has(n.slug)) cay.push(dung(n));
  }
  return cay;
}

interface HinhHoc {
  gocRong: number;
  gocCao: number;
  truongRong: number;
  truongCao: number;
  vienRong: number;
  vienCao: number;
  khoang: number;
  khoangBac: number;
  le: number;
}

const HH: HinhHoc = {
  gocRong: 220,
  gocCao: 84,
  truongRong: 200,
  truongCao: 76,
  vienRong: 180,
  vienCao: 68,
  khoang: 24,
  khoangBac: 56,
  le: 40,
};

interface TheXep {
  slug: string;
  x: number;
  y: number;
  rong: number;
  cao: number;
  laTruong: boolean;
  con: TheXep[];
  dx?: number;
  dy?: number;
}
interface Khoi {
  goc: TheXep[];
  rong: number;
  cao: number;
}

function dich(n: TheXep, x: number, y: number): void {
  n.dx = (n.dx ?? 0) + x;
  n.dy = (n.dy ?? 0) + y;
}

function chotViTri(n: TheXep, x = 0, y = 0): void {
  x += n.dx ?? 0;
  y += n.dy ?? 0;
  n.x += x;
  n.y += y;
  n.con.forEach((c) => chotViTri(c, x, y));
  delete n.dx;
  delete n.dy;
}

function xepHang(khoi: Khoi[], cot: number, khoang: number): Khoi {
  const hang: Khoi[][] = [];
  for (let i = 0; i < khoi.length; i += cot) hang.push(khoi.slice(i, i + cot));
  const rong = Math.max(
    0,
    ...hang.map((h) => h.reduce((s, b) => s + b.rong, 0) + (h.length - 1) * khoang),
  );
  let y = 0;
  const goc: TheXep[] = [];
  for (const h of hang) {
    let x = 0;
    for (const b of h) {
      b.goc.forEach((n) => {
        dich(n, x, y);
        goc.push(n);
      });
      x += b.rong + khoang;
    }
    y += Math.max(...h.map((b) => b.cao)) + khoang;
  }
  return { goc, rong, cao: Math.max(0, y - khoang) };
}

function theXepThanhViTri(goc: readonly TheXep[], ra: ViTri[]): void {
  for (const n of goc) {
    ra.push({ slug: n.slug, x: n.x, y: n.y, rong: n.rong, cao: n.cao });
    theXepThanhViTri(n.con, ra);
  }
}

/** Xếp ba bậc thẻ cố định (gốc, người có người báo cáo, chuyên viên); thử 1 đến 6 cột rồi chọn bố cục gần khung 16:10 nhất. */
export function xepSoDo(goc: readonly NutSoDo[]): { nut: ViTri[]; rong: number; cao: number } {
  if (!goc.length) return { nut: [], rong: 0, cao: 0 };
  const g = HH;
  const sapXep = (cot: number): Khoi => {
    const dung = (n: NutSoDo, sau: number): Khoi => {
      const laTruong = n.con.length > 0;
      const bac = !laTruong ? 3 : sau === 0 ? 1 : 2;
      const rong = bac === 1 ? g.gocRong : bac === 2 ? g.truongRong : g.vienRong;
      const cao = bac === 1 ? g.gocCao : bac === 2 ? g.truongCao : g.vienCao;
      const khoiCon = n.con.map((c) => dung(c, sau + 1));
      const nhom = khoiCon.filter((b) => b.goc[0].laTruong);
      const vien = khoiCon.filter((b) => !b.goc[0].laTruong);
      // Nhóm có cả trưởng phòng lẫn chuyên viên: chuyên viên đứng một cột bên cạnh, không rơi xuống dưới nhánh sâu nhất.
      const nhanh = nhom.length && vien.length ? [...nhom, xepHang(vien, 1, g.khoang)] : khoiCon;
      const con = xepHang(nhanh, cot, g.khoang);
      const rongKhoi = Math.max(rong, con.rong);
      con.goc.forEach((c) => dich(c, (rongKhoi - con.rong) / 2, cao + g.khoangBac));
      return {
        goc: [
          {
            slug: n.slug,
            x: (rongKhoi - rong) / 2,
            y: 0,
            rong,
            cao,
            laTruong,
            con: con.goc,
          },
        ],
        rong: rongKhoi,
        cao: cao + (con.goc.length ? g.khoangBac + con.cao : 0),
      };
    };
    const kq = xepHang(
      goc.map((r) => dung(r, 0)),
      cot,
      g.khoangBac,
    );
    return { ...kq, rong: kq.rong + g.le * 2, cao: kq.cao + g.le * 2 };
  };
  let tot = sapXep(1);
  let diemTot = -Infinity;
  for (let cot = 1; cot <= 6; cot++) {
    const ung = cot === 1 ? tot : sapXep(cot);
    const heSo = Math.min(1200 / ung.rong, 700 / ung.cao, 1);
    const phu = (ung.rong * ung.cao * heSo * heSo) / (1200 * 700);
    const diem = heSo * (0.8 + phu * 0.2);
    if (diem > diemTot) {
      tot = ung;
      diemTot = diem;
    }
  }
  tot.goc.forEach((r) => {
    dich(r, g.le, g.le);
    chotViTri(r);
  });
  const nut: ViTri[] = [];
  theXepThanhViTri(tot.goc, nut);
  return { nut, rong: tot.rong, cao: tot.cao };
}

/** Mỗi quan hệ có cổng ra, đường ngang và làn cột riêng (chuyển thể `routeReportingEdges`). */
export function duongNoiSoDo(goc: readonly NutSoDo[], nut: readonly ViTri[]): DuongNoi[] {
  const vt = new Map(nut.map((n) => [n.slug, n]));
  const ra: DuongNoi[] = [];
  const tham = (cha: NutSoDo): void => {
    const p = vt.get(cha.slug);
    const con = cha.con.map((c) => ({ c, v: vt.get(c.slug) })).filter((x): x is { c: NutSoDo; v: ViTri } => !!x.v);
    if (p && con.length) {
      const khoang = HH.khoang;
      const cot = new Map<number, { c: NutSoDo; v: ViTri }[]>();
      for (const k of con) {
        const ls = cot.get(k.v.x) ?? [];
        ls.push(k);
        cot.set(k.v.x, ls);
      }
      const lan: { k: { c: NutSoDo; v: ViTri }; x: number; cong: number }[] = [];
      for (const ls of cot.values()) {
        ls.sort((a, b) => a.v.y - b.v.y);
        ls.forEach((k, hang) => lan.push({ k, x: k.v.x - (khoang * (hang + 1)) / (ls.length + 1), cong: 0 }));
      }
      lan.sort((a, b) => a.x - b.x);
      lan.forEach((l, i) => {
        l.cong = p.x + khoang / 2 + ((p.rong - khoang) * (i + 1)) / (lan.length + 1);
      });
      const trai = lan.filter((l) => l.x < l.cong);
      const phai = lan.filter((l) => l.x >= l.cong).reverse();
      const duong = [...trai, ...phai];
      const day = p.y + p.cao;
      const hangDau = Math.min(...con.map((k) => k.v.y));
      duong.forEach((l, i) => {
        const yNgang = day + ((hangDau - day) * (i + 1)) / (duong.length + 1);
        const yCuoi = l.k.v.y + l.k.v.cao / 2;
        const diem = [
          [l.cong, day],
          [l.cong, yNgang],
          [l.x, yNgang],
          [l.x, yCuoi],
          [l.k.v.x, yCuoi],
        ];
        ra.push({
          cha: cha.slug,
          con: l.k.c.slug,
          d: diem.map(([x, y], j) => `${j ? 'L' : 'M'} ${x} ${y}`).join(' '),
        });
      });
    }
    cha.con.forEach(tham);
  };
  goc.forEach(tham);
  return ra;
}

export function zoomKep(z: number): number {
  return Math.min(2, Math.max(0.2, z));
}

export function vuaKhung(
  soDo: { rong: number; cao: number },
  khung: { rong: number; cao: number },
): { zoom: number; x: number; y: number } {
  const le = 40;
  const zoom =
    soDo.rong <= 0 || soDo.cao <= 0
      ? 1
      : Math.min(
          1,
          Math.max(1, khung.rong - le * 2) / soDo.rong,
          Math.max(1, khung.cao - le * 2) / soDo.cao,
        );
  return { zoom, x: (khung.rong - soDo.rong * zoom) / 2, y: (khung.cao - soDo.cao * zoom) / 2 };
}

/** Vừa kéo xong thì cú bấm sinh ra sau khi nhả chuột không được mở thẻ. */
export function chanClickSauKeo(vuaKeo: boolean): boolean {
  return vuaKeo;
}

/** Di chuyển đủ xa mới tính là kéo, để bấm hơi rung tay vẫn mở thẻ. */
export function laKeoThat(dx: number, dy: number, nguong: number): boolean {
  return Math.hypot(dx, dy) >= nguong;
}
