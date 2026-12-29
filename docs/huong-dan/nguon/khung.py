# Khung dàn trang A4: cắt ảnh, hàm dựng khối, CSS, xuất PDF bằng Chrome. Mỗi trang là một <section> cao đúng 297mm.
from pathlib import Path
from PIL import Image, ImageDraw

S = Path(__file__).resolve().parent
A = S / 'anh'
C = S / 'cat'
C.mkdir(exist_ok=True)
(S / 'xem').mkdir(exist_ok=True)
TRANG = ['BIA', 'MUCLUC']
MUC = []


def cat(ten, hop, ra=None, che=()):
    im = Image.open(next(A.glob(ten + '.*'))).convert('RGB')
    d = ImageDraw.Draw(im)
    for h, m in che:
        d.rectangle(h, fill=m)
    im.crop(hop).save(C / f'{ra or ten}.png')


def c15(ten, x0, y0, x1, y1, ra=None):
    cat(ten, tuple(int(v * 1.5) for v in (x0, y0, x1, y1)), ra)


def cat_het():
    cat('w0-thumuc', (0, 0, 1108, 512), che=[((30, 258, 158, 278), 'white')])
    cat('w1-cai', (8, 2, 980, 284))
    cat('w2-ten', (10, 2, 906, 416))
    cat('w3-sansang', (8, 6, 984, 408))
    cat('w4-capnhat', (8, 2, 904, 296))
    cat('w5-khoiphuc', (8, 2, 952, 296))
    c15('t-phong-van', 290, 35, 1070, 810)
    c15('t-hop-thu', 0, 0, 1360, 700)
    c15('t-doi', 0, 0, 1360, 850)
    c15('t-tong-quan', 232, 0, 1360, 780)
    c15('t-phieu', 232, 0, 1360, 660)
    c15('t-lich', 232, 0, 1360, 780)
    c15('t-tuan-nay', 232, 0, 1360, 700)
    c15('t-bai', 320, 150, 1040, 690)
    c15('t-3d', 0, 0, 1360, 850)
    c15('t-ceo', 232, 40, 1040, 700)
    c15('t-cai-dat', 232, 0, 1360, 800)
    c15('t-hop-thu-2', 232, 0, 1360, 470)
    c15('t-vai-mo-rong', 240, 60, 1352, 690)
    c15('t-bat-vai', 330, 250, 1030, 600)
    c15('n-ds-hai', 0, 0, 760, 270)
    c15('n-xem-b', 0, 0, 1360, 440)
    cat('s-qc', (0, 0, 1152, 775), 's-qc-a')
    cat('s-qc', (0, 775, 1152, 1508), 's-qc-b')
    cat('s-qc', (0, 1508, 1152, 2051), 's-qc-c')
    for t in ('s-tele-1 s-tele-2 s-tele-3 s-tx-1 s-tx-2 s-tx-3 s-gh-1 s-gh-2 t-giao-viec '
              'm-doi m-hop-thu m-ceo m-bai m-dang-nhap m-cong-ty n-tao-cty s-qc-hom-nay').split():
        Image.open(A / f'{t}.png').convert('RGB').save(C / f'{t}.png')
    im = Image.open(C / 's-tx-1.png')
    im.crop((0, 0, im.width, im.height - 8)).save(C / 's-tx-1.png')
    im = Image.open(C / 's-tx-2.png')
    im.crop((0, 0, im.width, int(im.height * .415))).save(C / 's-tx-2a.png')


def so(n):
    return f'<i class="so">{n}</i>'


def anh(ten, w='100%', chu='', dau=(), cls=''):
    d = ''.join(f'<i class="dau" style="left:{x}%;top:{y}%">{n}</i>' for n, x, y in dau)
    cap = f'<figcaption>{chu}</figcaption>' if chu else ''
    return f'<figure class="{cls}" style="width:{w}"><div class="khung"><img src="cat/{ten}.png">{d}</div>{cap}</figure>'


def buoc(*ds):
    return '<ol class="buoc">' + ''.join(f'<li>{x}</li>' for x in ds) + '</ol>'


def hop(loai, chu):
    t = {'ok': 'Đạt khi', 'luu': 'Lưu ý', 'cam': 'Cẩn thận'}[loai]
    return f'<div class="hop {loai}"><b>{t}</b><span>{chu}</span></div>'


def hai(a, b, cls=''):
    return f'<div class="hai {cls}"><div>{a}</div><div>{b}</div></div>'


def bang(dau, ds, cot):
    return ('<table><colgroup>' + ''.join(f'<col style="width:{c}">' for c in cot.split()) + '</colgroup><tr>'
            + ''.join(f'<th>{x}</th>' for x in dau) + '</tr>'
            + ''.join('<tr>' + ''.join(f'<td>{x}</td>' for x in r) + '</tr>' for r in ds) + '</table>')


MH = '<span class="mh">Hình minh hoạ</span> '


def mh(chu):
    return f'<figcaption>{MH}{chu}</figcaption>'


def chat(ten, ds):
    return f'<div class="tele"><div class="tt">{ten}</div>' + ''.join(f'<div class="bb {a}">{t}</div>' for a, t in ds) + '</div>'


def form(tieu, ds, nut):
    return (f'<div class="gh"><h3>{tieu}</h3>'
            + ''.join(f'<div class="r"><label>{a}</label><div class="o {c}">{b}</div></div>' for a, b, c in ds)
            + f'<div class="nut">{nut}</div></div>')


CHAN = 'Hướng dẫn cài đặt và sử dụng · bản 5.3.91'


def vo(n, chuong, tieu, dan, than):
    return (f'<section id="p{n}"><header><span>{chuong}</span><span>Văn phòng AI</span></header><h1>{tieu}</h1>'
            + (f'<p class="dan">{dan}</p>' if dan else '')
            + f'<div class="than">{than}</div><footer><span>{CHAN}</span><b>{n}</b></footer></section>')


def trang(chuong, tieu, *than, muc=None, dan=''):
    n = len(TRANG) + 1
    if muc:
        MUC.append((muc, tieu, n))
    TRANG.append(vo(n, chuong, tieu, dan, ''.join(than)))


CSS = '''@page{size:A4;margin:0}*{box-sizing:border-box}
body{margin:0;font:11.6pt/1.5 "Segoe UI",sans-serif;color:#1d2433;-webkit-print-color-adjust:exact}
section{width:210mm;height:297mm;padding:13mm 17mm 16mm;position:relative;overflow:hidden;break-after:page;background:#fff}
section:last-of-type{break-after:auto}
header{display:flex;justify-content:space-between;font-size:7.8pt;font-weight:600;color:#5d667a;letter-spacing:.04em;margin-bottom:6mm}
h1{font-size:23pt;line-height:1.2;margin:0 0 3mm;color:#152a6e;font-weight:700}
h2{font-size:13.5pt;margin:5mm 0 1.8mm;color:#152a6e}h3{margin:0 0 2.5mm;font-size:9.6pt}
p{margin:0 0 2.5mm}.dan{color:#4b5468;font-size:12pt}ul{margin:0 0 2mm;padding-left:5mm}
code{font:10.3pt Consolas,monospace;background:#eef1f8;padding:.2mm 1.2mm;border-radius:1mm;color:#152a6e}
footer{position:absolute;left:17mm;right:17mm;bottom:8mm;display:flex;justify-content:space-between;font-size:7.8pt;color:#5d667a;border-top:.25mm solid #dfe3ec;padding-top:1.8mm}
footer b{color:#152a6e;font-size:9.5pt}
ol.buoc{list-style:none;counter-reset:b;margin:0 0 3mm;padding:0}
ol.buoc>li{counter-increment:b;position:relative;padding:0 0 2.2mm 9mm}
ol.buoc>li:before{content:counter(b);position:absolute;left:0;top:.4mm;width:5.6mm;height:5.6mm;border-radius:50%;background:#1e3a9c;color:#fff;font-size:9pt;font-weight:700;text-align:center;line-height:5.4mm}
figure{margin:0 0 3mm}.giua{margin-left:auto;margin-right:auto}
.khung{position:relative;border:.3mm solid #ccd3e2;border-radius:1.6mm;font-size:0}.khung img{width:100%;border-radius:1.4mm}
figcaption{font-size:9.2pt;color:#5d667a;margin:1.2mm 0 0;text-align:center}
.dau,.so{font-style:normal;display:inline-block;width:4.8mm;height:4.8mm;border-radius:50%;background:#d92d20;color:#fff;font:700 7.8pt/4.7mm "Segoe UI";text-align:center}
.dau{position:absolute;transform:translate(-50%,-50%);box-shadow:0 0 0 .5mm #fff}
.so{width:4.2mm;height:4.2mm;font-size:7.2pt;line-height:4.1mm;vertical-align:.2mm}
.hop{display:flex;gap:3mm;border-radius:1.6mm;padding:2.1mm 3mm;margin:0 0 2.8mm;font-size:10.8pt}.hop>b{flex:0 0 19mm}
.hop.ok{background:#e8f6ee}.hop.ok>b{color:#157347}.hop.luu{background:#eef3ff}.hop.luu>b{color:#1e3a9c}.hop.cam{background:#fff1e6}.hop.cam>b{color:#b4480a}
table{width:100%;border-collapse:collapse;margin:0 0 3.5mm;font-size:10.8pt;table-layout:fixed}
th{text-align:left;font-size:9.4pt;color:#5d667a;border-bottom:.4mm solid #1e3a9c;padding:1mm 1.6mm}
td{border-bottom:.25mm solid #e1e5ee;padding:1.6mm 1.6mm;vertical-align:top}
.hai{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:6mm;align-items:start;margin-bottom:3mm}.hai.rong{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr)}
.bon{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4mm}
.mh{background:#e6e9f1;color:#4b5468;border-radius:1mm;padding:.1mm 1.4mm;font-weight:600}
.tele{background:#dfe9dc;border-radius:2.4mm;overflow:hidden;padding-bottom:2.4mm;font-size:9.6pt}
.tele .tt{background:#46698a;color:#fff;font-weight:600;padding:1.8mm 3mm;margin-bottom:2mm}
.bb{margin:1.3mm 2.6mm;padding:1.5mm 2.4mm;border-radius:2mm;background:#fff;width:fit-content;max-width:84%}.bb.toi{background:#d9fdd3;margin-left:auto}
.app{display:grid;grid-template-columns:50% 50%;border:.3mm solid #ccd3e2;border-radius:2mm;overflow:hidden;height:70mm;font-size:8.6pt}
.tb{background:#f3f1ec;padding:3mm 2.2mm}.tb b{display:block;margin-bottom:1.5mm}.tb u,.tb em{display:block;text-decoration:none;font-style:normal;padding:.8mm 1.6mm;border-radius:1mm}
.tb u:first-of-type{background:#e2ded4;font-weight:600}.tb em{padding-left:5mm;color:#5d667a}
.nd{padding:3mm;display:flex;flex-direction:column;justify-content:space-between;background:#fff}.o1{color:#5d667a;font-size:7.6pt}
.o2{border:.3mm solid #cfc9bb;border-radius:2mm;padding:2.4mm;font:9pt Consolas;display:flex;justify-content:space-between}
.o2 span{font:600 7pt "Segoe UI";background:#b0532f;color:#fff;border-radius:1mm;padding:.6mm 1.4mm}
.gh{border:.3mm solid #d0d7de;border-radius:2mm;padding:3.6mm;font-size:9.8pt;background:#fff}
.gh .r{display:grid;grid-template-columns:31% 69%;align-items:center;margin-bottom:1.7mm}.gh label{font-weight:600}
.gh .o{border:.3mm solid #d0d7de;border-radius:1.2mm;padding:1.1mm 2mm;background:#f6f8fa}.gh .chon{border-color:#d92d20;box-shadow:0 0 0 .3mm #d92d20;background:#fff}
.gh .nut{background:#1a7f37;color:#fff;font-weight:600;border-radius:1.2mm;padding:1.2mm 3mm;width:fit-content;margin:2.4mm 0 0 auto}
.rongform{width:86%;margin:0 auto 3mm}
.ml{display:grid;grid-template-columns:1fr 1fr;gap:2.4mm 9mm;margin:1mm 0 2.4mm}.nm h2{margin:0 0 1mm;font-size:13pt}
.nm h2 i{font-style:normal;display:inline-block;background:#1e3a9c;color:#fff;border-radius:1.3mm;width:7mm;height:7mm;line-height:6.8mm;text-align:center;margin-right:2.4mm;font-size:11pt}
.nm a{display:flex;gap:2.4mm;color:inherit;text-decoration:none;padding:.62mm 0;font-size:10.4pt;border-bottom:.25mm solid #e1e5ee}
.nm a span{color:#1e3a9c;font-weight:700;flex:0 0 7mm}.nm a b{margin-left:auto;color:#5d667a}
ul.kiem{list-style:none;padding:0}ul.kiem li{padding:1.3mm 0 1.3mm 8mm;position:relative;border-bottom:.25mm solid #e1e5ee}
ul.kiem li:before{content:"";position:absolute;left:.5mm;top:1.8mm;width:4mm;height:4mm;border:.4mm solid #1e3a9c;border-radius:.8mm}
.ghi{background:#f6f8fc;border-radius:2mm;padding:3.4mm 4mm;margin-top:3mm}.ghi table{margin:1.5mm 0}.ghi td:first-child{width:42%}.ghi td{height:7.4mm}
.bia{padding:0;background:#152a6e;color:#fff}.bia .bt{padding:30mm 20mm 12mm}.bia small{font-weight:600;color:#ffc46b;font-size:11pt}
.bia h1{color:#fff;font-size:44pt;margin:4mm 0}.bia p{font-size:15pt;line-height:1.5;color:#dfe6ff}
.bia img{width:170mm;margin-left:20mm;border-radius:3mm}
.bd{position:absolute;bottom:20mm;left:20mm;right:20mm;display:flex;gap:14mm;font-size:11pt}.bd b{display:block;color:#ffc46b;font-size:8.6pt}'''


def xuat(ra):
    TRANG[0] = ('<section class="bia"><div class="bt"><small>Hướng dẫn có hình, từng bước</small><h1>Văn phòng AI</h1>'
                '<p>Cài đặt, kết nối, ra lệnh và duyệt ngay trong đoạn chat CEO,<br>quảng cáo Facebook, quản lý nhiều công ty</p></div>'
                '<img src="cat/t-3d.png"><div class="bd"><div><b>Dành cho</b>Chủ cửa hàng và người cài đặt</div>'
                '<div><b>Phiên bản</b>5.3.91</div><div><b>Ngày</b>28/12/2026</div></div></section>')
    ml = ''
    for k, t in {'A': 'Cài đặt', 'B': 'Kết nối', 'C': 'Sử dụng hằng ngày', 'D': 'Quảng cáo Facebook', 'E': 'Nhiều công ty', 'F': 'Bảo trì'}.items():
        ml += f'<div class="nm"><h2><i>{k}</i>{t}</h2>' + ''.join(
            f'<a href="#p{s}"><span>{m}</span>{ti}<b>{s}</b></a>' for m, ti, s in MUC if m[0] == k) + '</div>'
    TRANG[1] = vo(2, 'MỤC LỤC', 'Làm theo thứ tự này',
                  'Cài lần đầu: làm hết phần A, rồi B1, B2, B4. Phần B3, C9, C12, D và E chỉ làm khi cần.',
                  f'<div class="ml">{ml}</div>' + hop('luu', 'Ảnh chụp dùng công ty mẫu “Mỹ Phẩm Xanh”. Chấm đỏ có số trong ảnh ứng với '
                  'số đỏ trong lời hướng dẫn. Hình ghi “Hình minh hoạ” là hình vẽ lại, màn hình thật có thể khác đôi chút.'))
    (S / 'sach.html').write_text('<!doctype html><html lang="vi"><meta charset="utf-8"><title>Văn phòng AI: hướng dẫn cài đặt và sử dụng</title>'
                                 f'<style>{CSS}</style>' + ''.join(TRANG) + '</html>', encoding='utf-8')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome')
        g = b.new_page(viewport={'width': 794, 'height': 1123})
        g.goto((S / 'sach.html').as_uri())
        g.wait_for_timeout(1500)
        print('con trong (mm):', g.evaluate('''()=>[...document.querySelectorAll('section')].map((s,i)=>{const f=s.querySelector('footer'),t=s.querySelector('.than');
          return t?(i+1)+':'+((f.getBoundingClientRect().top-t.getBoundingClientRect().bottom)*25.4/96).toFixed(0):''}).join(' ')'''))
        print('anh hong:', g.evaluate('()=>[...document.images].filter(i=>!i.naturalWidth).length'))
        g.pdf(path=str(ra), prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
        for k in range(len(TRANG)):
            g.locator('section').nth(k).screenshot(path=str(S / 'xem' / f'{k + 1:02}.png'))
        b.close()
    print(len(TRANG), 'trang', Path(ra).stat().st_size // 1024, 'KB')
