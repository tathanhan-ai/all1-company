// typescript ~5.9 / src/portal-v2/features/chu/useBaiBatLen.ts / Trạng thái cửa sổ "Bài Fanpage chờ duyệt": bài nào đang hiện, "Để sau", "Bài tiếp", nút trên thanh đầu trang
import { useEffect, useState } from 'react';

import {
  baiChoDuyet,
  baiTiepTheo,
  chonBaiBatLen,
  docBaiDeSau,
  ghiBaiDeSau,
  khoaDeSau,
  viTriCho,
} from './baiBatLenLogic.js';
import type { BaiTuan } from './chuApi.js';
import type { BoDuyetBai } from './useDuyetBai.js';

const NHIP_GIO_MS = 30_000;

export interface UseBaiBatLenOpts {
  bo: BoDuyetBai;
  dangKhoiTao: boolean;
  coCauHoiDangBat: boolean;
  coLanDoDangBat: boolean;
  /** Mở web từ link báo có bài chờ: bật lại cả bài đã "Để sau". */
  tuLinkBao?: boolean;
}

export interface CuaSoBai {
  /** Bài đang hiện trên cửa sổ (null: cửa sổ đóng). */
  bai: BaiTuan | null;
  viTri: { thuTu: number; tong: number } | null;
  coBaiTiep: boolean;
  /** Bài vừa đồng ý ngay trước bài đang hiện, còn Hoàn tác được. */
  vuaDongYTruoc: BaiTuan | null;
  /** Số bài còn chờ đồng ý (nút trên thanh đầu trang). */
  soCho: number;
  /** Mốc giờ dùng để chọn bài (quá giờ đăng). */
  now: number;
  /** Mở đúng một bài (nút "Xem & duyệt" / "Xem" của lịch tuần). */
  moBai: (maBai: string) => void;
  /** Nút trên thanh đầu trang: bỏ hết "Để sau", bật lại từ bài chờ sớm nhất. */
  moLaiTuDau: () => void;
  deSau: (bai: BaiTuan) => void;
  baiTiep: (bai: BaiTuan) => void;
  /** Đã đồng ý hay bỏ xong: sang bài chờ kế tiếp (hết bài thì đóng sau khi hết hạn Hoàn tác). */
  sauKhiQuyet: () => void;
  /** Đã bấm "Nhắn AI sửa": cất bài này (bản này) khỏi cửa sổ. */
  sauKhiNhanSua: (bai: BaiTuan) => void;
}

export function useBaiBatLen({
  bo,
  dangKhoiTao,
  coCauHoiDangBat,
  coLanDoDangBat,
  tuLinkBao = false,
}: UseBaiBatLenOpts): CuaSoBai {
  const [luc, setLuc] = useState(() => Date.now());
  const [daDeSau, setDaDeSau] = useState<ReadonlySet<string>>(() =>
    tuLinkBao ? new Set<string>() : docBaiDeSau(),
  );
  const [dangMo, setDangMo] = useState<string | null>(null);
  // Bài vừa đồng ý chủ đã tự đóng cửa sổ: không giữ lại cho tới hết hạn Hoàn tác nữa.
  const [daDongVuaDongY, setDaDongVuaDongY] = useState('');

  useEffect(() => {
    const nhip = setInterval(() => setLuc(Date.now()), NHIP_GIO_MS);
    return () => clearInterval(nhip);
  }, []);

  const vuaDongYGoc = bo.vuaDongY;
  useEffect(() => {
    if (!vuaDongYGoc) return;
    setLuc(Date.now());
    const hen = setTimeout(() => setLuc(Date.now()), Math.max(0, vuaDongYGoc.den - Date.now()) + 50);
    return () => clearTimeout(hen);
  }, [vuaDongYGoc]);

  const khoaVuaDongY = vuaDongYGoc ? `${vuaDongYGoc.maBai}:${vuaDongYGoc.den}` : '';
  const vuaDongY =
    vuaDongYGoc && khoaVuaDongY !== daDongVuaDongY && luc < vuaDongYGoc.den ? vuaDongYGoc : null;
  const ds = bo.duLieu?.bai ?? [];

  const bai = chonBaiBatLen(
    { dangKhoiTao, coCauHoiDangBat, coLanDoDangBat, daDeSau, dangMo, vuaDongY, now: luc },
    ds,
  );
  const truoc =
    bai && vuaDongY && vuaDongY.maBai !== bai.ma_bai
      ? (ds.find((b) => b.ma_bai === vuaDongY.maBai && b.trang_thai === 'dong_y') ?? null)
      : null;

  const ghiDeSau = (next: ReadonlySet<string>) => {
    setDaDeSau(next);
    ghiBaiDeSau(next);
  };
  const themDeSau = (b: BaiTuan) => {
    if (!baiChoDuyet([b], luc).length) return;
    ghiDeSau(new Set(daDeSau).add(khoaDeSau(b)));
  };

  return {
    bai,
    viTri: bai ? viTriCho(ds, bai, luc) : null,
    coBaiTiep: bai ? baiTiepTheo(ds, bai, daDeSau, luc) !== null : false,
    vuaDongYTruoc: truoc,
    soCho: baiChoDuyet(ds, luc).length,
    now: luc,
    moBai: (maBai) => {
      setLuc(Date.now());
      setDangMo(maBai);
    },
    moLaiTuDau: () => {
      setLuc(Date.now());
      ghiDeSau(new Set());
      setDangMo(null);
    },
    deSau: (b) => {
      themDeSau(b);
      if (vuaDongY) setDaDongVuaDongY(khoaVuaDongY);
      setDangMo(null);
    },
    baiTiep: (b) => {
      const tiep = baiTiepTheo(ds, b, daDeSau, luc);
      themDeSau(b);
      setDangMo(tiep?.ma_bai ?? null);
    },
    sauKhiQuyet: () => setDangMo(null),
    sauKhiNhanSua: (b) => {
      themDeSau(b);
      setDangMo(null);
    },
  };
}
