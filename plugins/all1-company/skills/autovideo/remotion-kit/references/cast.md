# Bộ nhân vật cartoon + cảm xúc (`src/cast/`)

Phong cách phẳng (kiểu Adventure Time). Mỗi nhân vật cao gốc 460px (viewBox `-20 0 300 460`), chỉnh `size` để scale.

```tsx
import { CartoonChar, Boss, Accountant, Marketer, Support, Mom, Seller, Customer, AiBot, Mentor,
         Icon, PopText, Chip, Background, C, FONT, sceneOpacity, faceSVG, faceRobot } from "../cast";
import type { Expr, CPose } from "../cast";
```

## 10 nhân vật

| Component | Vai | Phụ kiện |
|---|---|---|
| `CartoonChar` | nhân vật chính, linh hoạt nhất | áo olive, nhiều `pose` |
| `Boss` | sếp / người thuê | vest, cà vạt, râu |
| `Accountant` | kế toán | kính, máy tính bỏ túi |
| `Marketer` | làm nội dung | tai nghe, laptop |
| `Support` | chăm khách | headset, bong bóng chat |
| `Mom` | mẹ bỉm kinh doanh | tóc búi, bế bé |
| `Seller` | người bán hàng | tạp dề, máy tính tiền, thùng hàng |
| `Customer` | khách | túi mua sắm, điện thoại |
| `AiBot` | trợ lý AI | robot, cảm xúc hiện qua mắt LED |
| `Mentor` | người đồng hành | giơ tay vẫy |

## 13 cảm xúc (`Expr`), dùng chung mọi nhân vật

`neutral · happy · tired · sad · angry · surprised · worried · thinking · confused · excited · talk · relieved · determined`

`talk` = miệng há nhấp nháy, dùng khi nhân vật đang nói.

## Props

- **CartoonChar**:
  - `pose?: CPose`, gồm `stand | tired | happy | talk | point | cheer | overwhelm | worried | relieved | think | walk`
  - `expr?`, `shirt?` (màu áo), `size?`, `bob?`
  - `lean?` (nghiêng người, độ), `head?` (nghiêng đầu, độ; truyền `Math.sin(f/8)*3` để đầu lắc nhẹ)
- **Boss / Accountant**: `pose?: "stand" | "talk"`, `expr?`, `size?`, `bob?`
- **Marketer / Support / Mom / Seller / Customer / AiBot / Mentor**: `expr?`, `size?`, `bob?`

```tsx
<CartoonChar pose="overwhelm" expr="tired" size={1.3} head={Math.sin(frame / 7) * 5} />
<Boss pose="talk" expr="talk" />
<AiBot expr="happy" size={0.9} />
```

## Icon SVG (`<Icon name size color sw />`), không dùng emoji

`chat cart megaphone receipt plan pen bot moon kanban box code clock coin check question refresh scale wallet money user userplus xmark arrow bulb ask tasklist app course lock`

## Tiện ích trong `lib.tsx`

- `C`: bảng màu (bg0, bg1, teal, amber, pink, violet, white, muted, red, ink).
- `FONT`: chuỗi font-family.
- `Background`: nền tối có đốm màu trôi và lưới chấm.
- `PopText`: chữ bật spring.
- `Chip`: nhãn viên thuốc trượt lên.
- `sceneOpacity(f, dur)`: fade vào/ra cảnh.
- `ease(f, [a,b], [x,y])`: nội suy có easing.

## Kỹ thuật

- Nhân vật là chuỗi SVG, inject qua `dangerouslySetInnerHTML`.
- Toàn bộ cảm xúc định nghĩa ở 1 chỗ: `face.ts` (`faceSVG` cho người, `faceRobot` cho AiBot). Thêm cảm xúc mới chỉ cần sửa file này.
- Thêm nhân vật mới: copy 1 entry trong `Cast.tsx`, đổi màu áo + phụ kiện, tái dùng `legs()`, `limb()`, `torso()`, `head()`, `faceSVG()`.
- Bộ này hợp video vui, gần gũi. Với thương hiệu nghiêm túc thì dùng minh hoạ đồ vật (xem formats.md mục 4).
