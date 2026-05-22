"""ShadeMatch — Feature 1: ShadeMatch Engine

Handles undertone verdict generation using Claude AI and local logic.
Cross-references product color temperature against detected undertone.
"""

import logging
from typing import Optional

from config import ANTHROPIC_API_KEY

logger = logging.getLogger(__name__)


# ── Claude AI wrapper ───────────────────────────────────────────────

def _call_claude(prompt: str, max_tokens: int = 200) -> str:
    """Send a prompt to Claude and return the text response.

    Falls back to a rule-based response if the API key is not set or
    the call fails.
    """
    if not ANTHROPIC_API_KEY:
        logger.warning("ANTHROPIC_API_KEY not set — using rule-based fallback")
        return ""

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text.strip()
    except Exception as exc:
        logger.error("Claude API call failed: %s", exc)
        return ""


# ── Undertone verdict engine ────────────────────────────────────────

# Temperature groups: which color families are warm, cool, or neutral.
WARM_COLORS = {
    "red", "orange", "coral", "peach", "terracotta", "rust", "bronze",
    "gold", "copper", "warm_brown", "camel", "olive", "warm_pink",
    "salmon", "apricot", "amber", "honey", "maroon", "brick",
}

COOL_COLORS = {
    "blue", "purple", "violet", "pink", "fuchsia", "magenta", "silver",
    "platinum", "ash", "cool_brown", "taupe", "mauve", "lavender",
    "lilac", "icy_blue", "emerald", "teal", "cool_grey",
}

NEUTRAL_COLORS = {
    "nude", "beige", "ivory", "mushroom", "greige", "soft_white",
    "black", "charcoal", "mid_grey", "cream", "champagne",
}

# Undertone → color group compatibility
UNDERTONE_COMPATIBILITY = {
    "warm": {"best": WARM_COLORS, "caution": NEUTRAL_COLORS, "worst": COOL_COLORS},
    "cool": {"best": COOL_COLORS, "caution": NEUTRAL_COLORS, "worst": WARM_COLORS},
    "neutral": {"best": WARM_COLORS | COOL_COLORS, "caution": set(), "worst": set()},
}

# Depth-based recommendations
DEPTH_RECOMMENDATIONS = {
    "light": {
        "best": "pastels, light nudes, soft pinks, muted berries",
        "avoid": "dark, heavy colors that overpower fair skin",
    },
    "medium": {
        "best": "rich berries, rose, mauve, coral, brick red",
        "avoid": "extremely pale nudes that wash you out",
    },
    "deep": {
        "best": "deep berries, wine, plum, bronze, rich reds",
        "avoid": "pale, ashy shades that look chalky",
    },
    "rich": {
        "best": "vibrant jewel tones, deep wine, burgundy, gold, copper",
        "avoid": "muted, dusty shades that appear dull",
    },
}


def get_undertone_verdict(
    undertone: str,
    depth: str,
    product_color: str,
    product_type: str,
    use_claude: bool = True,
) -> dict:
    """Generate a full verdict for whether a product color matches the user's tone.

    Returns a dict with:
      - verdict:   "works" | "caution" | "mismatch"
      - label:     emoji + short label
      - explanation: human-readable string
      - alternatives: list of suggested alternative colors
      - deep_advice: depth-specific recommendation
    """
    undertone = undertone.lower().strip()
    depth = depth.lower().strip()
    product_color = product_color.lower().strip().replace(" ", "_")

    # ── Try Claude first ─────────────────────────────────────────
    if use_claude and ANTHROPIC_API_KEY:
        claude_verdict = _get_claude_verdict(undertone, depth, product_color, product_type)
        if claude_verdict:
            return claude_verdict

    # ── Rule-based fallback ──────────────────────────────────────
    compatibility = UNDERTONE_COMPATIBILITY.get(undertone, UNDERTONE_COMPATIBILITY["neutral"])

    if product_color in compatibility["best"]:
        verdict = "works"
    elif product_color in compatibility["caution"]:
        verdict = "caution"
    elif product_color in compatibility["worst"]:
        verdict = "mismatch"
    else:
        # Unknown color — try partial match
        if any(w in product_color for w in WARM_COLORS):
            verdict = "works" if undertone == "warm" else "mismatch"
        elif any(c in product_color for c in COOL_COLORS):
            verdict = "works" if undertone == "cool" else "mismatch"
        else:
            verdict = "caution"

    label_map = {
        "works": ("✅", "Perfect Match"),
        "caution": ("⚠️", "Use with Caution"),
        "mismatch": ("❌", "Tone Mismatch"),
    }
    emoji, label = label_map[verdict]

    explanation = _build_explanation(verdict, undertone, depth, product_color, product_type)
    alternatives = _suggest_alternatives(verdict, undertone, depth, product_type)
    depth_advice = _get_depth_advice(depth)

    return {
        "verdict": verdict,
        "label": f"{emoji} {label}",
        "explanation": explanation,
        "alternatives": alternatives,
        "deep_advice": depth_advice,
    }


def _get_claude_verdict(
    undertone: str,
    depth: str,
    product_color: str,
    product_type: str,
) -> Optional[dict]:
    """Use Claude AI to generate a natural-language verdict."""
    prompt = f"""You are a professional color analyst and personal stylist.

The user has:
- Skin undertone: {undertone} (warm/cool/neutral)
- Skin depth: {depth} (light/medium/deep/rich)

They are considering: {product_type} in color "{product_color}"

Give them a JSON response (no markdown, pure JSON object) with exactly these keys:
1. "verdict" — one word: "works", "caution", or "mismatch"
2. "explanation" — one sentence explaining why it does or doesn't work with their undertone (under 25 words)
3. "alternatives" — an array of exactly 2 specific alternative colors that WOULD work for their undertone

Be direct and specific. No generic advice."""

    text = _call_claude(prompt, max_tokens=300)
    if not text:
        return None

    import json
    import re
    try:
        # Try to extract JSON from the response
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            data = json.loads(match.group())
            emoji_map = {"works": "✅", "caution": "⚠️", "mismatch": "❌"}
            label_map = {"works": "Perfect Match", "caution": "Use with Caution", "mismatch": "Tone Mismatch"}
            verdict = data.get("verdict", "caution")
            return {
                "verdict": verdict,
                "label": f"{emoji_map.get(verdict, '❓')} {label_map.get(verdict, 'Unknown')}",
                "explanation": data.get("explanation", ""),
                "alternatives": data.get("alternatives", []),
                "deep_advice": _get_depth_advice(depth),
            }
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.warning("Failed to parse Claude verdict JSON: %s", exc)

    return None


def _build_explanation(
    verdict: str,
    undertone: str,
    depth: str,
    product_color: str,
    product_type: str,
) -> str:
    """Build a human-readable explanation string."""
    display_color = product_color.replace("_", " ").title()
    undertone_names = {
        "warm": "warm (golden/peachy)",
        "cool": "cool (rosy/blue-ish)",
        "neutral": "neutral (balanced)",
    }
    tone_name = undertone_names.get(undertone, undertone)

    if verdict == "works":
        return (
            f"This {display_color} {product_type} complements your {tone_name} "
            f"skin tone beautifully — the undertones align perfectly."
        )
    elif verdict == "caution":
        return (
            f"This {display_color} {product_type} may need some consideration "
            f"with your {tone_name} skin — it's a neutral shade that can go "
            f"either way depending on the finish."
        )
    else:
        return (
            f"This {display_color} {product_type} clashes with your {tone_name} "
            f"skin tone — the color temperature fights your natural undertone "
            f"rather than enhancing it."
        )


def _suggest_alternatives(
    verdict: str,
    undertone: str,
    depth: str,
    product_type: str,
) -> list:
    """Suggest 2–3 alternative colors based on undertone and depth."""
    if undertone == "warm":
        suggestions = ["Terracotta", "Coral", "Warm Bronze"]
    elif undertone == "cool":
        suggestions = ["Mauve", "Rose", "Cool Berry"]
    else:
        suggestions = ["Rosewood", "Dusty Pink", "Mauve"]

    depth_map = {
        "light": ["Soft Nude", "Light Peach"],
        "medium": ["Rich Rose", "Berry"],
        "deep": ["Deep Wine", "Plum"],
        "rich": ["Burgundy", "Gold Bronze"],
    }

    depth_suggestions = depth_map.get(depth, [])
    combined = suggestions + depth_suggestions
    # Return unique, max 3
    seen = set()
    unique = []
    for s in combined:
        if s.lower() not in seen:
            seen.add(s.lower())
            unique.append(s)
        if len(unique) >= 3:
            break
    return unique


def _get_depth_advice(depth: str) -> str:
    """Return depth-specific styling advice."""
    advice_map = {
        "light": "For fair skin, lean toward soft, muted versions of your undertone's best colors. Pastels and light nudes work beautifully.",
        "medium": "Medium skin tones shine in rich, saturated colors. Berries, roses, and brick tones will look stunning.",
        "deep": "Deep skin can carry bold, intense colors. Deep berries, wines, and bronzes will complement your complexion.",
        "rich": "Rich skin tones glow in jewel tones and metallics. Don't be afraid of vibrant, high-contrast colors.",
    }
    return advice_map.get(depth, "Choose colors that match your undertone for the best result.")
