/**
 * Khoá đăng nhập cho truy cập từ xa (Cloudflare Tunnel), cách làm lấy từ 9router (MIT).
 * Trên máy (127.0.0.1, không tiêu đề chuyển tiếp) giữ nguyên; mọi yêu cầu đi qua tunnel phải đăng nhập bằng mật khẩu.
 */

import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';

import Fastify from 'fastify';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { AgentStateStore } from '../src/agentStateStore.js';
import {
  CAC_BUOC_KHOA_MS,
  dangKyDangNhapTuXa,
  ghiMatKhau,
  kiemMatKhau,
  phienHopLe,
  taoPhien,
} from '../src/dangNhapTuXa.js';
import { createHttpServer } from '../src/httpServer.js';

const TOKEN = 'ma-may-chu-thu-0123456789';
const MAT_KHAU = 'mat-khau-dung-123';
const TEN_MIEN = 'office.vi-du.vn';
const TU_XA = {
  host: TEN_MIEN,
  'cf-connecting-ip': '203.0.113.7',
  'x-forwarded-for': '203.0.113.7',
  'x-forwarded-proto': 'https',
  accept: 'text/html',
};
const NGUON = { origin: `https://${TEN_MIEN}` };

describe('đăng nhập từ xa', () => {
  let goc: string;
  let tinh: string;

  beforeEach(() => {
    goc = fs.mkdtempSync(path.join(os.tmpdir(), 'dang-nhap-'));
    tinh = fs.mkdtempSync(path.join(os.tmpdir(), 'dang-nhap-spa-'));
    fs.writeFileSync(path.join(tinh, 'index.html'), '<!doctype html><title>office</title>');
  });

  afterEach(() => {
    fs.rmSync(goc, { recursive: true, force: true });
    fs.rmSync(tinh, { recursive: true, force: true });
  });

  async function mayChu() {
    const { app } = await createHttpServer({
      embedded: false,
      host: '127.0.0.1',
      port: 0,
      token: TOKEN,
      store: new AgentStateStore(),
      staticDir: tinh,
      packageRoot: path.join(tinh, 'pixel-office'),
      thuMucDangNhap: goc,
    });
    return app;
  }

  function cookieTu(setCookie: string | string[] | undefined): string {
    const dong = Array.isArray(setCookie) ? setCookie[0] : setCookie;
    return String(dong ?? '').split(';')[0] ?? '';
  }

  it('khớp băm scrypt do lệnh Python ghi (cùng định dạng tệp)', () => {
    fs.mkdirSync(path.join(goc, 'secrets'), { recursive: true });
    fs.writeFileSync(
      path.join(goc, 'secrets', 'web-dang-nhap.json'),
      JSON.stringify({
        thuat_toan: 'scrypt',
        n: 16384,
        r: 8,
        p: 1,
        muoi: '00112233445566778899aabbccddeeff',
        bam: 'de0950b80f19e7a37242856309019b161884b11c21f56c18337742eb5479fc13',
      }),
    );
    expect(kiemMatKhau(goc, 'Mật khẩu thử 123')).toBe(true);
    expect(kiemMatKhau(goc, 'Mat khau thu 123')).toBe(false);
  });

  it('trên máy giữ nguyên như cũ, không đòi đăng nhập', async () => {
    const app = await mayChu();
    try {
      const res = await app.inject({
        method: 'GET',
        url: '/',
        headers: { host: '127.0.0.1:3100' },
      });
      expect(res.statusCode).toBe(200);
    } finally {
      await app.close();
    }
  });

  it('chưa đặt mật khẩu: từ xa không vào được, trang đăng nhập nói rõ', async () => {
    const app = await mayChu();
    try {
      const vao = await app.inject({ method: 'GET', url: '/', headers: TU_XA });
      expect(vao.statusCode).toBe(302);
      expect(vao.headers.location).toBe('/dang-nhap');
      const trang = await app.inject({ method: 'GET', url: '/dang-nhap', headers: TU_XA });
      expect(trang.statusCode).toBe(200);
      expect(trang.body).toContain('chưa mở cho truy cập từ xa');
      const dn = await app.inject({
        method: 'POST',
        url: '/api/dang-nhap',
        headers: { ...TU_XA, ...NGUON },
        payload: { mat_khau: '123456' },
      });
      expect(dn.statusCode).toBe(403);
      const api = await app.inject({
        method: 'GET',
        url: '/api/health',
        headers: { ...TU_XA, accept: '*/*' },
      });
      expect(api.statusCode).toBe(401);
    } finally {
      await app.close();
    }
  });

  it('đăng nhập đúng cấp cookie HttpOnly Secure, rồi vào được trang', async () => {
    ghiMatKhau(goc, MAT_KHAU);
    const app = await mayChu();
    try {
      const dn = await app.inject({
        method: 'POST',
        url: '/api/dang-nhap',
        headers: { ...TU_XA, ...NGUON },
        payload: { mat_khau: MAT_KHAU },
      });
      expect(dn.statusCode).toBe(200);
      const sc = String(dn.headers['set-cookie']);
      expect(sc).toMatch(/^vp_phien=/);
      expect(sc).toContain('HttpOnly');
      expect(sc).toContain('Secure');
      expect(sc).toContain('SameSite=Lax');
      const vao = await app.inject({
        method: 'GET',
        url: '/',
        headers: { ...TU_XA, cookie: cookieTu(dn.headers['set-cookie']) },
      });
      expect(vao.statusCode).toBe(200);
    } finally {
      await app.close();
    }
  });

  it('khác nguồn thì không đăng nhập được', async () => {
    ghiMatKhau(goc, MAT_KHAU);
    const app = await mayChu();
    try {
      const dn = await app.inject({
        method: 'POST',
        url: '/api/dang-nhap',
        headers: { ...TU_XA, origin: 'https://ke-gian.example' },
        payload: { mat_khau: MAT_KHAU },
      });
      expect(dn.statusCode).toBe(403);
    } finally {
      await app.close();
    }
  });

  it('sai 5 lần thì khoá 30 giây, bộ đếm ghi xuống ổ', async () => {
    ghiMatKhau(goc, MAT_KHAU);
    const app = await mayChu();
    try {
      const sai = () =>
        app.inject({
          method: 'POST',
          url: '/api/dang-nhap',
          headers: { ...TU_XA, ...NGUON },
          payload: { mat_khau: 'sai' },
        });
      const dau = await sai();
      expect(dau.statusCode).toBe(401);
      expect(dau.json().error).toContain('Còn 4 lần');
      for (let i = 0; i < 3; i++) await sai();
      const thu5 = await sai();
      expect(thu5.statusCode).toBe(429);
      expect(Number(thu5.headers['retry-after'])).toBeLessThanOrEqual(CAC_BUOC_KHOA_MS[0] / 1000);
      // Đang khoá thì mật khẩu đúng cũng không vào.
      const dung = await app.inject({
        method: 'POST',
        url: '/api/dang-nhap',
        headers: { ...TU_XA, ...NGUON },
        payload: { mat_khau: MAT_KHAU },
      });
      expect(dung.statusCode).toBe(429);
      expect(fs.existsSync(path.join(goc, 'state', 'web-dang-nhap-sai.json'))).toBe(true);
      // IP khác không bị khoá theo.
      const khac = await app.inject({
        method: 'POST',
        url: '/api/dang-nhap',
        headers: { ...TU_XA, ...NGUON, 'cf-connecting-ip': '198.51.100.9' },
        payload: { mat_khau: MAT_KHAU },
      });
      expect(khac.statusCode).toBe(200);
    } finally {
      await app.close();
    }
  });

  it('từ xa không dùng được link có mã, cửa sổ dòng lệnh, hook, đặt mật khẩu và đổi cấu hình tunnel', async () => {
    ghiMatKhau(goc, MAT_KHAU);
    const app = await mayChu();
    try {
      const cookie = `vp_phien=${taoPhien(goc)}; pa_session=${TOKEN}`;
      const cam = [
        { method: 'GET', url: `/?token=${TOKEN}` },
        { method: 'GET', url: '/terminal/1' },
        { method: 'POST', url: '/api/hooks/claude' },
        { method: 'POST', url: '/api/tu-xa/mat-khau' },
        { method: 'POST', url: '/api/v5/tu-xa/bat' },
        { method: 'POST', url: '/api/v5/telegram/cai' },
        { method: 'POST', url: '/api/v5/telegram/ma-ghep' },
        { method: 'POST', url: '/api/v6/tao-nhan-vat/ma' },
        { method: 'POST', url: '/api/auth/session-cookie' },
      ] as const;
      for (const y of cam) {
        const res = await app.inject({
          ...y,
          headers: { ...TU_XA, ...NGUON, cookie },
          payload: {},
        });
        expect(res.statusCode, y.url).toBe(403);
      }
    } finally {
      await app.close();
    }
  });

  it('đăng xuất mọi máy làm phiên cũ hết hiệu lực', async () => {
    ghiMatKhau(goc, MAT_KHAU);
    const app = await mayChu();
    try {
      const cu = taoPhien(goc);
      expect(phienHopLe(goc, cu)).toBe(true);
      const ra = await app.inject({
        method: 'POST',
        url: '/api/dang-xuat-moi-may',
        headers: { ...TU_XA, ...NGUON, cookie: `vp_phien=${cu}` },
        payload: {},
      });
      expect(ra.statusCode).toBe(200);
      expect(phienHopLe(goc, cu)).toBe(false);
      const vao = await app.inject({
        method: 'GET',
        url: '/',
        headers: { ...TU_XA, cookie: `vp_phien=${cu}` },
      });
      expect(vao.statusCode).toBe(302);
    } finally {
      await app.close();
    }
  });

  it('đổi mật khẩu: cần mật khẩu cũ, mật khẩu mới đủ dài, phiên cũ hết hiệu lực', async () => {
    ghiMatKhau(goc, MAT_KHAU);
    const app = await mayChu();
    try {
      const cu = taoPhien(goc);
      const goi = (body: object) =>
        app.inject({
          method: 'POST',
          url: '/api/doi-mat-khau',
          headers: { ...TU_XA, ...NGUON, cookie: `vp_phien=${cu}` },
          payload: body,
        });
      expect((await goi({ cu: 'sai', moi: 'mat-khau-moi-1' })).statusCode).toBe(401);
      expect((await goi({ cu: MAT_KHAU, moi: 'ngan' })).statusCode).toBe(400);
      const ok = await goi({ cu: MAT_KHAU, moi: 'mat-khau-moi-1' });
      expect(ok.statusCode).toBe(200);
      expect(kiemMatKhau(goc, 'mat-khau-moi-1')).toBe(true);
      expect(phienHopLe(goc, cu)).toBe(false);
      expect(phienHopLe(goc, cookieTu(ok.headers['set-cookie']).replace(/^vp_phien=/, ''))).toBe(
        true,
      );
    } finally {
      await app.close();
    }
  });

  it('trên máy, chủ (có cookie mã máy chủ) đặt được mật khẩu; lệnh không có cookie thì không', async () => {
    const app = await mayChu();
    try {
      const hdr = { host: '127.0.0.1:3100', origin: 'http://127.0.0.1:3100' };
      const khong = await app.inject({
        method: 'POST',
        url: '/api/tu-xa/mat-khau',
        headers: hdr,
        payload: { moi: MAT_KHAU },
      });
      expect(khong.statusCode).toBe(403);
      const co = await app.inject({
        method: 'POST',
        url: '/api/tu-xa/mat-khau',
        headers: { ...hdr, cookie: `pa_session=${TOKEN}` },
        payload: { moi: MAT_KHAU },
      });
      expect(co.statusCode).toBe(200);
      expect(kiemMatKhau(goc, MAT_KHAU)).toBe(true);
      const tt = await app.inject({
        method: 'GET',
        url: '/api/tu-xa/trang-thai-dang-nhap',
        headers: { host: '127.0.0.1:3100' },
      });
      expect(tt.json()).toEqual({ ok: true, da_dat_mat_khau: true });
    } finally {
      await app.close();
    }
  });
});

describe('cửa chặn gắn quyền cho yêu cầu đã đăng nhập', () => {
  it('bỏ cookie mã và Bearer trình duyệt tự gửi, gắn mã máy chủ, đổi Host về máy', async () => {
    const goc = fs.mkdtempSync(path.join(os.tmpdir(), 'dang-nhap-gan-'));
    try {
      ghiMatKhau(goc, MAT_KHAU);
      const app = Fastify();
      dangKyDangNhapTuXa(app, { goc, maMayChu: TOKEN });
      app.get('/xem', async (request) => ({
        cookie: request.headers.cookie ?? '',
        authorization: request.headers.authorization ?? null,
        host: request.headers.host,
      }));
      const khach = await app.inject({
        method: 'GET',
        url: '/xem',
        headers: {
          ...TU_XA,
          accept: '*/*',
          authorization: 'Bearer doan-mo',
          cookie: 'pa_session=doan-mo; khac=1',
        },
      });
      expect(khach.statusCode).toBe(401);
      const res = await app.inject({
        method: 'GET',
        url: '/xem',
        headers: {
          ...TU_XA,
          accept: '*/*',
          authorization: 'Bearer doan-mo',
          cookie: `pa_session=doan-mo; vp_phien=${taoPhien(goc)}; khac=1`,
        },
      });
      expect(res.statusCode).toBe(200);
      const body = res.json() as { cookie: string; authorization: string | null; host: string };
      expect(body.authorization).toBeNull();
      expect(body.cookie).toContain(`pa_session=${TOKEN}`);
      expect(body.cookie).not.toContain('doan-mo');
      expect(body.cookie).toContain('khac=1');
      expect(body.host.startsWith('127.0.0.1')).toBe(true);
      await app.close();
    } finally {
      fs.rmSync(goc, { recursive: true, force: true });
    }
  });
});
