# 7 định dạng video: chọn cái nào, dựng thế nào

| # | Định dạng | Hợp với | Mức tự động | Code trong kit |
|---|---|---|---|---|
| 1 | **Explainer cast** | mẹo, bản tin, cách làm từng bước, giải thích khái niệm | cao nhất: chỉ sửa 2 file | `src/explainer/` + `src/cast/` |
| 2 | **Người que theo cảnh** | quảng cáo nhiều cảnh, mỗi câu thoại là 1 cảnh diễn minh hoạ nỗi đau/giải pháp | trung bình: mỗi hình cảnh mới phải dựng tay | `src/stick/` |
| 3 | **Ráp footage** | có clip quay màn hình / demo sản phẩm thật | trung bình: phải chọn vùng crop + mốc highlight | `src/footage/` |
| 4 | **Đồ hoạ thương hiệu** | khách nghiêm túc (trường học, tài chính, y tế), không hợp cartoon | thấp: vẽ minh hoạ SVG riêng | tự viết, xem mục 4 |
| 5 | **Montage ffmpeg** | ghép clip/ảnh CÓ SẴN + nhạc, tri ân, highlight | không dùng Remotion | `references/ffmpeg-montage.md` |
| 6 | **Lớp chữ nền trong suốt** | clip AI (ảnh/video tạo sẵn) cần phụ đề, thẻ keyword, logo, chữ chốt | cao: chỉ sửa JSON | `kit/src/overlay/` + `references/overlay-workflow.md` |
| 7 | **Montage Remotion** | ghép nhiều clip AI có chuyển cảnh hiệu ứng (whip, zoom_blur, flash), cắt theo beat | cao: chỉ sửa JSON | `kit/src/overlay/Montage.tsx` + `references/overlay-workflow.md` mục 7 |

Được phép trộn: đoạn nào có footage thì dùng footage, đoạn nào không có thì dùng nhân vật.

---

Với clip do công cụ AI tạo (người thật/cảnh quay giả lập), đường mặc định là **6** (chữ nền trong suốt rồi ghép bằng ffmpeg): clip gốc chỉ qua một lần encode nên không đổi màu. Dùng **7** khi thật sự cần chuyển cảnh có hiệu ứng.

## 1. Explainer cast (mặc định cho video nội dung)

Cấu trúc beat trong `script.tsx`:
- `hero` (id `hook`): gồm `tag`, `titleLines` (mỗi dòng có `t`, `c`, `size`, trong đó c = white/amber/teal) và `sub?`, `chips` (3 chip).
  - Frame 0 là tiêu đề to. Từ 2.8s đến 3.5s tiêu đề thu nhỏ lên đầu, rồi 3 chip bật lần lượt theo `HOOK_CUE`, trải trong khoảng 55% đầu hook.
- `point`: gồm `tag?`, `title`, `sub?`, `chips` (2–3 chip), `char { who, pose, expr }`, `bot?` (AiBot cảm xúc), `side?` (nhân vật phụ).
  - Chip tự trải đều từ frame 22 tới khoảng 62% cảnh.
- `cta`: gồm `topA`, `topB`, `btn`, `label`, `sub`.

Màu nhấn đổi bằng `META.accent` ("amber" hoặc "teal"). Muốn thêm bảng màu khác thì sửa `C` trong `src/cast/lib.tsx`.

Size tiêu đề hero: một dòng 20–26 ký tự thì dùng khoảng 80–92. Dòng dài hơn thì giảm size, đừng để chữ tràn khung.

Mở rộng: cần một loại cảnh mới (vd `compare` so sánh 2 cột, `steps` checklist) thì thêm 1 kind vào union `Beat`, viết 1 component trong `scenes.tsx`, rồi thêm nhánh trong `Explainer.tsx`.

## 2. Người que theo cảnh (quảng cáo)

- **Rig**: `<StickFigure x y scale pose facing style>` vẽ trong `<svg>`, với `y` = vị trí hông. Pose gồm các góc khớp: `head`, `armL`, `armR`, `legL`, `legR` (độ), `mood` (-1 buồn → 1 vui), `drop` (sụp vai).
- **Động tác theo frame** (`motions.ts`): `mStand`, `mJuggle` (quá tải), `mThink`, `mLookUp`, `mPresent`, `mCheer` (+`jump(f)` làm dy), `mShrug`, `mSad`, `mPoint`, `mNod`, `mWave(f,i)` (đám đông), `mThrow`. Nhân vật PHẢI chuyển động, đứng im nhìn rất chết.
- **Mẫu cảnh** đã hiệu quả: mỗi `visual` là 1 hàm vẽ riêng. Ví dụ:
  - hook tung hứng nhiều việc
  - điện thoại hiện tin nhắn dồn lúc nửa đêm
  - biểu đồ view phẳng
  - người đứng giữa nhiều ngã rẽ có dấu "?"
  - đám đông mờ và 1 người chính nản
  - ví mỏng + thùng hàng gạch chéo
  - bánh răng tự quay (tự động hoá)
  - người thảnh thơi + mặt trời (lấy lại thời gian)
- **Helper nên viết kèm**:
  - `Fig`: bọc StickFigure, thêm quầng sáng và nhún nhẹ.
  - `Chip`: nhãn nổi, lơ lửng theo sin.
  - `XMark`: dấu ✕ vẽ SVG.
  - `Phone`: khung điện thoại SVG.
  - `Sparkles`: dùng `random(seed)` của remotion để hạt đứng yên giữa các lần render.
- **Nhiều chiến dịch, 1 component**: thêm prop `campaign`, tra ra bảng màu + danh sách cảnh + nhạc + watermark. Mỗi video mới chỉ thêm 1 entry, không copy component.
- Chuyển cảnh dùng `@remotion/transitions` `TransitionSeries` với `springTiming`, xen kẽ fade và slide.
- Quảng cáo hiển thị **headline to theo từng cảnh**, đồng bộ với giọng cảnh đó, thay cho caption karaoke. Đã hook-first nên không cần 3s hero.

## 3. Ráp footage (clip quay màn hình)

1. Cắt sẵn đoạn cần dùng: `ffmpeg -ss A -to B -i src.mp4 -an -r 30 -c:v libx264 -crf 18 public/<comp>/s1.mp4`.
2. Probe kích thước nguồn (`ffprobe`), truyền `srcW` và `srcH` vào `<Shot>`.
3. Chọn `fx/fy` là điểm trong ảnh NGUỒN cần đưa vào giữa khung, `zoom` từ 1.6 đến 2.4 cho UI đọc được trên màn dọc. Ken Burns bằng `zoomTo`/`fxTo`.
4. Highlight đúng chỗ trên UI: `const p = toCard(nx, ny, cardW, cardH, fx, fy, zoom, srcW)` rồi vẽ `<Ring x={p.x} y={p.y} w h from={wordF(id, i)} />`.
5. Chữ bật theo giọng: `<PopWords a={3} b={6} text="Chỉ cần ra lệnh" wordAt={(i) => wordF("hook", i)} size={84} glow />`.
6. Caption: `<SceneCaptions lines={CAPTIONS[id]} />` đặt trong Sequence của cảnh.

```tsx
const { DURS, STARTS, TOTAL, wordF } = buildTimeline(IDS, VO_SECONDS, CAPTIONS, { pad: 0.3, padLast: 0.7 });
<Sequence from={STARTS[1]} durationInFrames={DURS[1]}>
  <Grid />
  <div style={{ position: "absolute", top: 420 }}>
    <Shot src="demo/s1.mp4" cardW={1000} cardH={760} fx={1180} fy={420} zoom={1.9} zoomTo={2.1} dur={DURS[1]} srcH={1020}>
      <Ring {...toCard(1240, 380, 1000, 760, 1180, 420, 1.9)} w={300} h={90} from={wordF("demo", 4)} />
    </Shot>
  </div>
  <SceneCaptions lines={CAPTIONS["demo"]} />
  <Audio src={staticFile("demo/voiceover/demo.mp3")} />
</Sequence>
```
- Nhịp quảng cáo thì đặt `pad` 0.3. Nhạc có thể im ở hook cho cú mở nặng. Ví dụ đường cong volume:
  `interpolate(f, [0, S1-2, S1+14, ..., TOTAL-45, TOTAL], [0, 0, .15, ..., .15, 0])`

## 4. Đồ hoạ thương hiệu (khách nghiêm túc)

- Bảng màu theo thương hiệu (vd navy + vàng gold + trắng), có thanh nhận diện xuyên suốt. Logo đặt trong thẻ trắng bo tròn ở trên cùng.
- Minh hoạ là **đồ vật vẽ SVG** (laptop, bằng cấp, biểu đồ đi lên, điện thoại chat, đồng hồ), KHÔNG cartoon vui nhộn. Lấp khoảng trống bằng lớp icon bay mờ ở nền.
- Listicle "N lý do": gồm intro, N thẻ đánh số (`NumBadge` + tiêu đề + 1 `NotePill` viền nhấn) và cta.
- Khách hay gửi sẵn nhạc: chép vào `public/<comp>/bgm.mp3`, volume khoảng 0.17, fade 2 đầu.
- Chừa trống khoảng 20% đáy.

## Hướng đã thử và LOẠI (đừng đề xuất lại nếu không có lý do mới)

- **Chỉ có chữ, không nhân vật**: người xem thấy khô, thiếu điểm neo cảm xúc.
- **1 file Lottie nhân vật chạy suốt**: nhân vật không đổi động tác theo câu nên nhìn "đứng im gõ máy". Ghép nhiều file Lottie mỗi cảnh một file thì không giữ được cùng 1 nhân vật.
- **Nhân vật 2D tự vẽ từ đầu**: xấu và tốn thời gian. Dùng bộ `cast` có sẵn.
- **Tấm bìa riêng ở đầu video**: bỏ, thay bằng hook hero ngay frame 0.
