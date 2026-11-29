// Be Vietnam Pro — font thiết kế riêng cho tiếng Việt (đủ dấu, hiện đại)
import {loadFont} from "@remotion/google-fonts/BeVietnamPro";

export const {fontFamily} = loadFont("normal", {
  weights: ["400", "500", "600", "700", "800"],
  subsets: ["latin", "vietnamese"],
});
