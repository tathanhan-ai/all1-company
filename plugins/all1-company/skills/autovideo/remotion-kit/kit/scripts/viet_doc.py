# -*- coding: utf-8 -*-
"""Phiên âm thuật ngữ tiếng Anh -> cách đọc tiếng Việt cho edge-tts (giọng vi-VN-NamMinh).

Vì sao: giọng đọc tiếng Việt gặp từ tiếng Anh (AI, agent, GitHub, Make...) sẽ đọc sai
hoặc lùng bùng. Ta viết phiên âm để TTS đọc gần đúng. CHỈ tác động LỜI ĐỌC truyền vào
edge-tts; chữ hiển thị trên màn hình (scenes) vẫn giữ nguyên "GitHub", "AI Agent"...

Dùng:
    from viet_doc import to_speech
    text = to_speech(text)   # gọi ngay trước khi synth

Thêm từ mới: bỏ vào dict TERMS bên dưới (key = từ tiếng Anh, value = cách đọc tiếng Việt).
Khớp NGUYÊN TỪ (word boundary), từ dài được thay trước nên "OpenAI" không bị "AI" phá.
"""
import re

# key: từ tiếng Anh (không phân biệt hoa thường, trừ "AI"); value: cách đọc tiếng Việt
TERMS = {
    # --- tên riêng / nền tảng (thay TRƯỚC vì dài hơn) ---
    "OpenAI": "Ô-pừn Ây-Ai",
    "ChatGPT": "Chát Gi-Pi-Ti",
    "GitHub": "Ghít-hấp",
    "Microsoft": "Mai-cờ-rô-sốp",
    "Anthropic": "An-trô-pic",
    "Foundry": "Phao-đri",
    "Langflow": "Lang-phờ-lâu",
    "OpenClaw": "Ô-pừn Clo",
    "WhatsApp": "Goát-áp",
    "Telegram": "Te-lê-gram",
    "Relevance": "Re-lơ-vừn",
    "Discord": "Đít-co",
    "Gemini": "Giê-mi-nai",
    "Flash": "Phờ-lát",
    "Ollama": "Ô-la-ma",
    "browser-use": "Brao-zơ diu",
    "Browser": "Brao-zơ",
    "browser": "brao-zơ",
    "Claude": "Cờ-lốt",
    "Cowork": "Cô-Guộc",
    "Codex": "Cô-đéc",
    "Copilot": "Cô-pai-lốt",
    "Cursor": "Cơ-sờ",
    "Sonnet": "Son-nét",
    "Siri": "Si-ri",
    "iPhone": "Ai-phôn",
    "Apple": "Áp-pồ",
    "Grok": "Grốc",
    "Mistral": "Mít-tran",
    "xAI": "ích-Ây-Ai",
    "Azure": "A-dua",
    "Dify": "Đi-phai",
    "Slack": "Sờ-léc",
    "Make": "Mếch",
    "Sora": "Sô-ra",
    "Kling": "Klinh",
    "Seedance": "Sít-đen-xơ",
    "Veo": "Vi-ô",
    "Fable": "Phây-bồ",
    "trending": "tren-đinh",
    "trend": "tren",
    "viral": "vai-rồ",
    "GPT": "Gi-Pi-Ti",
    "Google": "Gu-gồ",
    "Gems": "Gièm",
    "Meta": "Mê-ta",
    "Facebook": "Phây-búc",
    "Instagram": "In-sờ-ta-gram",
    "Reels": "Ri-lờ",
    "Muse Image": "Miu-dơ Im-mịt",
    "Muse": "Miu-dơ",
    "Messenger": "Me-sừn-jơ",
    "Stories": "sờ-to-ri",
    "Story": "sờ-to-ri",
    "Nano Banana": "Na-nô Ba-na-na",
    "Suno": "Su-nô",
    # --- sàn / TMĐT / bán hàng online VN ---
    "TikTok Shop": "Tóp Tóp Sóp",
    "TikTok": "Tóp Tóp",
    "Shopee": "Sô-pi",
    "Lazada": "La-da-đa",
    "UGC": "diu-gi-xi",
    "creator": "cri-ây-tờ",
    "review": "ri-viu",
    "view": "viu",
    "like": "lai",
    "voucher": "vau-chờ",
    "ROI": "rô-ai",
    "Accesstrade": "Ác-xét-trết",
    "NAPAS": "Na-pát",
    "hashtag": "hát-tác",
    "combo": "còm-bô",
    # --- thuật ngữ chung (hay gặp ở video quảng cáo / kinh doanh) ---
    "affiliate": "a-phi-li-ết",
    "marketing": "ma-két-ting",
    "livestream": "lai-strim",
    "live": "lai",
    "freeship": "phri-síp",
    "website": "web-sai",
    "fanpage": "phan-pây",
    "chatbot": "chát-bốt",
    "content": "con-ten",
    "online": "on-lai",
    "video": "vi-đi-ô",
    "web": "wép",
    "flagship": "phờ-lác-síp",
    "background": "bách-grao",
    "micro-SaaS": "mai-cờ-rô-sát",
    "preview": "pri-viu",
    "agent": "ây-giần",
    "email": "i-meo",
    "sheet": "sít",
    "SaaS": "sát",
    "code": "cốt",
    "Skills": "sờ-kiu",
    "Skill": "sờ-kiu",
    "Work": "Guộc",
    "copy": "cóp-pi",
    "form": "phom",
    "chip": "chíp",
    "link": "linh",
    "app": "áp",
    "inbox": "in-bốc",
    "page": "pây",
    "cloud": "cờ-lao",
    "comment": "còm-men",
    # --- "AI" để CUỐI + khớp phân biệt hoa thường (tránh đụng chữ "ai" tiếng Việt) ---
    "AI": "Ây-Ai",
}

# Biên dịch sẵn: (regex, chuỗi thay). Dài thay trước. "AI" phân biệt hoa thường.
_RULES = []
for _k in sorted(TERMS, key=len, reverse=True):
    _flags = 0 if _k == "AI" else re.IGNORECASE
    _RULES.append((re.compile(r"\b" + re.escape(_k) + r"\b", _flags), TERMS[_k]))


def to_speech(text: str) -> str:
    """Đổi các thuật ngữ tiếng Anh trong text thành phiên âm tiếng Việt để TTS đọc đúng."""
    for rgx, repl in _RULES:
        text = rgx.sub(repl, text)
    return text


if __name__ == "__main__":  # tự kiểm nhanh: python scripts/viet_doc.py
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    demos = [
        "người ta đang kiếm tiền thật bằng AI agent, không cần code",
        "công cụ như Make hay Relevance AI, làm affiliate bằng AI",
        "GitHub trending: Ollama, Langflow, browser-use, Dify",
        "OpenAI preview GPT, Claude lên Microsoft Foundry, Azure",
    ]
    for d in demos:
        print("IN :", d)
        print("OUT:", to_speech(d))
        print()
