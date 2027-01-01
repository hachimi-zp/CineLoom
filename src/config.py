"""CineLoom · 影织 — 全局路径、配音预设、LLM 配置与引擎选项。"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

PRESETS_DIR = BASE_DIR / "presets"
ASSETS_DIR = BASE_DIR / "assets"
SILHOUETTES_DIR = ASSETS_DIR / "silhouettes"
CHARACTERS_DIR = ASSETS_DIR / "characters"
CHARACTER_PACKS_DIR = ASSETS_DIR / "character_packs"
EDITORIAL_DIR = ASSETS_DIR / "editorial"
BGM_DIR = ASSETS_DIR / "bgm"
SFX_DIR = ASSETS_DIR / "sfx"
VOICE_UPLOAD_DIR = ASSETS_DIR / "voices"
OUTPUT_DIR = BASE_DIR / "output"
WEB_DIR = BASE_DIR / "web"
STAGE_DIR = WEB_DIR / "stage"

for _d in (PRESETS_DIR, SILHOUETTES_DIR, CHARACTERS_DIR, CHARACTER_PACKS_DIR, EDITORIAL_DIR, BGM_DIR, SFX_DIR, VOICE_UPLOAD_DIR, OUTPUT_DIR, WEB_DIR, STAGE_DIR):
    _d.mkdir(parents=True, exist_ok=True)

APP_VERSION = "V15.0.0"

# Short edge and fixed video rate. Master retains the caller's frame rate.
RENDER_PROFILES = {"master": (1080, None), "draft": (540, 24), "preview": (720, 30)}


def video_settings(profile, fps):
    if not isinstance(profile, str) or profile not in RENDER_PROFILES:
        raise ValueError("导出档位仅支持 master / draft / preview")
    short, fixed = RENDER_PROFILES[profile]
    return short, fixed or fps

ASPECT_DIMENSIONS = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
}

EDGE_VOICES = [
    {"id": "zh-CN-XiaoxiaoNeural", "name": "晓晓（知性叙事女声 · 推荐）", "gender": "女"},
    {"id": "zh-CN-YunxiNeural", "name": "云希（沉稳纪录片男声）", "gender": "男"},
    {"id": "zh-CN-XiaoyiNeural", "name": "晓伊（细腻诗意女声）", "gender": "女"},
    {"id": "zh-CN-YunjianNeural", "name": "云健（磁性历史解说男声）", "gender": "男"},
]

SEED_AUDIO_STYLES = {
    "tech_creator_female": "干净安静的专业录音棚内，一位声音温润清澈、中频饱满、绝不尖锐刺耳、节奏利落自然的中文女科技科普解说员（像跟朋友聊天拆解技术，吐字清晰松弛，有自然呼吸感，纯净干声，无音乐）说道：",
    "punchy_explainer": "干净安静的专业录音棚内，一位声音低沉磁性、温暖沉稳、绝不尖锐的中文科技男解说员（近距离聊天感，节奏紧凑，重音干脆，只录干声，无音乐）说道：",
    "susu_female": "干净安静的专业录音棚内，一位声音清澈温柔、知性优雅、节奏利落且极具故事感染力的中文女历史科普解说员（语速略快、咬字自然有呼吸感、克制沉稳、绝不要背景音乐、纯人声旁白）说道：",
    "docu_male": "干净安静的专业录音棚内，一位声音低沉磁性、克制温和、富有纪录片叙事感的中文男解说员（语速略快、自然停顿、绝不要背景音乐、纯人声旁白）说道：",
    "poetic_female": "安静温暖的深夜录音棚内，一位声音轻柔细腻、带着文学余韵和克制情绪起伏的中文女朗读者（自然流畅、有真实呼吸感、绝不要背景音乐、纯人声旁白）说道：",
}

DOUBAO_RECOMMENDED_SPEAKERS = {
    "vivi_2": ("seed-tts-2.0", "zh_female_vv_uranus_bigtts", "Vivi 2.0（自然流畅知性女声）"),
    "xiaohe_2": ("seed-tts-2.0", "zh_female_xiaohe_uranus_bigtts", "小何 2.0（温柔娓娓道来女声）"),
    "cancan_2": ("seed-tts-2.0", "zh_female_cancan_uranus_bigtts", "灿灿 2.0（清亮故事解说女声）"),
    "qingxin_2": ("seed-tts-2.0", "zh_female_qingxinnvsheng_uranus_bigtts", "清新女声 2.0（历史科普感）"),
    "yunzhou_2": ("seed-tts-2.0", "zh_male_m191_uranus_bigtts", "云舟 2.0（沉稳纪录片男声）"),
    "cancan_1": ("seed-tts-1.0", "zh_female_cancan_mars_bigtts", "灿灿 1.0（经典情感女声）"),
}

ALIGN_MODES = [
    {"id": "auto", "name": "智能自适应（原生词边界 → Whisper → NumPy VAD 气口吸附）"},
    {"id": "whisper_api", "name": "远程 Whisper API 强制对齐（需配置 WHISPER_API_KEY）"},
    {"id": "whisper_local", "name": "本地 faster-whisper 离线强制对齐"},
    {"id": "stable_ts", "name": "本地 stable-ts 中文词级对齐（可选）"},
    {"id": "vad", "name": "零依赖 NumPy VAD 静音气口吸附对齐"},
    {"id": "proportional", "name": "纯字数权重估算（最速回退）"},
]

SKY_PRESETS_META = [
    {"id": "moonlit_night", "name": "月夜深蓝（冷调静谧）"},
    {"id": "rainy_dusk", "name": "阴雨灰蓝（莫兰迪纪实）"},
    {"id": "bamboo_mist", "name": "烟雨竹青（水墨江南）"},
    {"id": "crimson_gloom", "name": "暗红压迫（至暗转折）"},
    {"id": "sunset_to_stars", "name": "落日沉海转星海（史诗高潮）"},
    {"id": "golden_dawn", "name": "破晓暖金（豁达余韵）"},
    {"id": "starlight_deep", "name": "静谧深空（追更落版）"},
    {"id": "indoor_dark", "name": "孤灯暗室（室内书房）"},
    {"id": "cyber_twilight", "name": "深蓝星穹（科幻/探索）"},
    {"id": "warm_study", "name": "琥珀书房（复古传记）"},
]

MOMENTUM_TRANSITIONS = {
    "whip_pan_left": "向左甩镜",
    "whip_pan_right": "向右甩镜",
    "zoom_match": "推近接力",
    "slide_match_up": "上推接力",
}

TRANSITION_OPTIONS = [
    {"id": "crossfade", "name": "电影叠化（Crossfade · 默认）"},
    {"id": "light_leak", "name": "暖金光晕转场（Light Leak）"},
    {"id": "diagonal_slash", "name": "刀锋斜切转场（Diagonal Slash · OP 感）"},
    {"id": "dip_black", "name": "黑场呼吸（Dip to Black）"},
    *({"id": key, "name": name} for key, name in MOMENTUM_TRANSITIONS.items()),
    {"id": "horizontal_wipe", "name": "横向擦除（Wipe）"},
    {"id": "none", "name": "硬切（Hard Cut）"},
]

SUBTITLE_STYLE_OPTIONS = [
    {"id": "cinema", "name": "经典电影描边（白字 + 橙金关键词）"},
    {"id": "karaoke", "name": "逐词高亮（同步语速流光）"},
    {"id": "vertical_seal", "name": "古风竖排印章（适配诗词/竖屏）"},
    {"id": "kinetic_card", "name": "大字金句卡（高潮弹入卡片）"},
]

CAMERA_PRESETS_META = [
    {"id": "dolly_in", "name": "缓推入画（Dolly In · 推荐）"},
    {"id": "dolly_out", "name": "缓拉展开（Dolly Out）"},
    {"id": "pan_right", "name": "向右横摇（Pan Right）"},
    {"id": "pan_left", "name": "向左横摇（Pan Left）"},
    {"id": "crane_up", "name": "升镜仰望（Crane Up）"},
    {"id": "drift_handheld", "name": "纪实呼吸感（Handheld Drift）"},
    {"id": "static", "name": "固定机位（Static）"},
]

MOOD_OPTIONS = [
    {"id": "dark", "name": "沉郁克制（D 小调弦乐）"},
    {"id": "melancholy", "name": "阴雨孤寂（低音大提琴）"},
    {"id": "tense", "name": "压迫递进（低频脉冲）"},
    {"id": "climax", "name": "辽阔绽放（大七和弦 + 星海钢琴）"},
    {"id": "calm", "name": "豁达通透（温暖余韵）"},
]

CLASSIC_SCENE_IDS = [
    "courtyard_hook",
    "rainy_river_boat",
    "four_lanterns_loss",
    "study_rain_lamp",
    "sunset_to_stars_epic",
    "starlight_outro",
]

# 中文 TTS 常见品牌/术语纠音字典（仅作用于口播文本，不改写画面字幕；剧本可通过 pronunciation 字段覆盖）
DEFAULT_PRONUNCIATION_MAP: dict[str, str] = {
    "Qwen": "千问",
    "GPT-4o": "G P T 4 o",
    "GPT-4.5": "G P T 4 点 5",
    "DeepSeek-R1": "DeepSeek R 1",
    "DeepSeek-V3": "DeepSeek V 3",
    "MoE": "M o E",
}


def reload_env() -> None:
    env_p = BASE_DIR / ".env"
    if env_p.exists():
        load_dotenv(env_p, override=True)


def get_port() -> int:
    return int(os.getenv("PORT", "5188"))


def get_llm_config() -> dict[str, str]:
    reload_env()
    return {
        "api_key": os.getenv("LLM_API_KEY", "").strip(),
        "base_url": os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1").strip().rstrip("/"),
        "model": os.getenv("LLM_MODEL", "deepseek-chat").strip() or "deepseek-chat",
    }
