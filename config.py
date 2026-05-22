"""ShadeMatch — Configuration Constants

API keys, endpoint URLs, and global settings.
Loads from .env via python-dotenv at app startup.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Perfect Corp YouCam API ──────────────────────────────────────────
PERFECTCORP_BASE = os.getenv(
    "PERFECTCORP_BASE",
    "https://yce-api-01.makeupar.com"
)
PERFECTCORP_API_KEY = os.getenv("PERFECTCORP_API_KEY", "")

# ── Anthropic / Claude AI ────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── Flask ────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-prod")

# ── Mock / Demo Mode ────────────────────────────────────────────────
# Automatically enabled when the Perfect Corp API key is missing, empty,
# or still set to the placeholder value from .env.example.
# Returns realistic mock data so the UI can be demoed end-to-end.
def _is_mock() -> bool:
    # Explicit override via env
    if os.getenv("SHADEMATCH_MOCK", "").lower() in ("1", "true", "yes"):
        return True
    # Auto-detect: placeholder or missing key
    key_ok = bool(PERFECTCORP_API_KEY) and PERFECTCORP_API_KEY != "your_key_here"
    return not key_ok

MOCK_MODE = _is_mock()

# ── Upload limits ────────────────────────────────────────────────────
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

# ── Perfect Corp endpoint paths (V2 S2S API) ─────────────────────────
# Each endpoint has two paths:
#   - "file": path for file upload (POST)
#   - "task": path prefix for task creation (POST) and polling (GET /{task_id})
#
# Correct paths verified from the Perfect Corp developer portal at
# yce.perfectcorp.com.  Placeholder paths are used for endpoints whose
# V2 S2S paths have not yet been confirmed.

ENDPOINTS = {
    # Feature 1 — Skin Tone Analysis
    # Accepts src_file_id (no features needed — the endpoint returns
    # facial attributes including undertone/depth info implicitly).
    "skin_tone_analysis": {
        "file": "/s2s/v2.0/file/face-attr-analysis",
        "task": "/s2s/v2.0/task/face-attr-analysis",
        "features": ["hairColor", "eyeColor", "lipColor", "eyebrowColor"],
    },

    # Feature 1 — Virtual Try-On (placeholder until real V2 paths confirmed)
    "makeup_vto": {
        "file": "/makeup-vto/files",
        "task": "/makeup-vto/tasks",
    },
    "ai_clothes": {
        "file": "/ai-clothes/files",
        "task": "/ai-clothes/tasks",
    },
    "ai_bag": {
        "file": "/ai-bag/files",
        "task": "/ai-bag/tasks",
    },
    "ai_scarf": {
        "file": "/ai-scarf/files",
        "task": "/ai-scarf/tasks",
    },
    "ai_hat": {
        "file": "/ai-hat/files",
        "task": "/ai-hat/tasks",
    },

    # Feature 2 — Skin Analysis
    "skin_analysis": {
        "file": "/s2s/v2.0/file/skin-analysis",
        "task": "/s2s/v2.0/task/skin-analysis",
    },

    # Feature 3 — Hair Analysis (placeholder until real V2 paths confirmed)
    "hair_type_detection": {
        "file": "/hair-type-detection/files",
        "task": "/hair-type-detection/tasks",
    },
    "hair_frizziness_detection": {
        "file": "/hair-frizziness-detection/files",
        "task": "/hair-frizziness-detection/tasks",
    },
    "hair_length_detection": {
        "file": "/hair-length-detection/files",
        "task": "/hair-length-detection/tasks",
    },
    "ai_hairstyle_generator": {
        "file": "/ai-hairstyle-generator/files",
        "task": "/ai-hairstyle-generator/tasks",
    },
    "hair_color": {
        "file": "/hair-color/files",
        "task": "/hair-color/tasks",
    },
}

# ── Product category → endpoint key mapping for try-on ───────────────
TRYON_ENDPOINTS = {
    "lipstick": "makeup_vto",
    "clothes": "ai_clothes",
    "bag": "ai_bag",
    "scarf": "ai_scarf",
    "hat": "ai_hat",
}
