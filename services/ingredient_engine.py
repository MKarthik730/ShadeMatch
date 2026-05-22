"""RoutineGuard — Feature 2: Ingredient Conflict Detection

Detects dangerous, cautionary, and power-pair ingredient combinations
from a user's product list and builds a personalised AM/PM routine.
"""

import logging
from typing import Optional

from config import ANTHROPIC_API_KEY

logger = logging.getLogger(__name__)


# ── Conflict Matrix ──────────────────────────────────────────────────

CONFLICTS = {
    ("retinol", "aha"): {
        "level": "danger",
        "reason": "Over-exfoliation and severe barrier damage",
        "fix": "Use Retinol on Mon/Wed/Fri nights, AHA on Tue/Thu nights",
    },
    ("retinol", "vitamin_c"): {
        "level": "danger",
        "reason": (
            "pH incompatibility — Vitamin C needs pH 2.5–3.5, "
            "Retinol needs pH 5.5–6.0. Neither works properly."
        ),
        "fix": "Vitamin C in the AM, Retinol at PM",
    },
    ("benzoyl_peroxide", "retinol"): {
        "level": "danger",
        "reason": "Benzoyl peroxide oxidises retinol, deactivating both",
        "fix": "Use on completely separate days",
    },
    ("benzoyl_peroxide", "vitamin_c"): {
        "level": "danger",
        "reason": "Benzoyl peroxide oxidises Vitamin C, rendering it ineffective",
        "fix": "Use on alternate days",
    },
    ("aha", "bha"): {
        "level": "caution",
        "reason": "Double exfoliation risk — can strip skin barrier",
        "fix": "Pick one per routine. AHA for surface, BHA for pores.",
    },
    ("vitamin_c", "niacinamide"): {
        "level": "caution",
        "reason": (
            "Older studies showed pH conflict, modern formulations "
            "are mostly fine"
        ),
        "fix": "If sensitive skin: Vitamin C AM, Niacinamide PM",
    },
    ("niacinamide", "hyaluronic_acid"): {
        "level": "power_pair",
        "reason": (
            "Excellent combo — niacinamide controls oil/pores, "
            "HA provides hydration"
        ),
        "fix": "Use together freely",
    },
    ("retinol", "hyaluronic_acid"): {
        "level": "power_pair",
        "reason": "HA soothes retinol irritation without interfering with its efficacy",
        "fix": "Apply HA first, then Retinol on top",
    },
    ("peptides", "vitamin_c"): {
        "level": "caution",
        "reason": "Ascorbic acid can cleave some peptide bonds at low pH",
        "fix": "Use at different times of day",
    },
    ("aha", "vitamin_c"): {
        "level": "caution",
        "reason": "Both are acidic — can cause irritation if used together",
        "fix": "Vitamin C AM, AHA PM on alternate nights",
    },
    ("retinol", "bha"): {
        "level": "danger",
        "reason": "Over-exfoliation and barrier damage risk",
        "fix": "Use Retinol on nights without BHA",
    },
    ("niacinamide", "retinol"): {
        "level": "power_pair",
        "reason": "Niacinamide buffers retinol irritation and supports barrier function",
        "fix": "Apply Niacinamide before Retinol at night",
    },
}

# ── Ingredient aliases ──────────────────────────────────────────────

ALIASES = {
    "retinol": ["retinol", "retinoid", "tretinoin", "retinaldehyde", "retinyl"],
    "vitamin_c": ["vitamin c", "ascorbic acid", "l-ascorbic acid", "ascorbyl", "vit c"],
    "aha": ["aha", "glycolic acid", "lactic acid", "mandelic acid", "alpha hydroxy acid"],
    "bha": ["bha", "salicylic acid", "beta hydroxy acid"],
    "niacinamide": ["niacinamide", "nicotinamide", "vitamin b3"],
    "hyaluronic_acid": ["hyaluronic acid", "hyaluronate", "ha", "sodium hyaluronate"],
    "benzoyl_peroxide": ["benzoyl peroxide", "bp", "benzoyl"],
    "peptides": ["peptides", "copper peptides", "matrixyl", "argireline"],
}

# Reverse lookup: any alias → canonical name
_ALIAS_TO_CANONICAL = {}
for canonical, aliases in ALIASES.items():
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.lower()] = canonical


def _normalise_ingredient(raw: str) -> Optional[str]:
    """Convert a user-typed ingredient string to a canonical key, or None."""
    cleaned = raw.strip().lower()
    # Direct match?
    if cleaned in _ALIAS_TO_CANONICAL:
        return _ALIAS_TO_CANONICAL[cleaned]
    # Partial match against alias list
    for alias, canonical in _ALIAS_TO_CANONICAL.items():
        if alias in cleaned or cleaned in alias:
            return canonical
    return None


# ── Skin concern -> relevant ingredients map ────────────────────────

CONCERN_INGREDIENTS = {
    "acne": {"bha", "niacinamide", "retinol", "benzoyl_peroxide"},
    "dark_spots": {"vitamin_c", "niacinamide", "aha", "retinol"},
    "dryness": {"hyaluronic_acid", "niacinamide", "peptides"},
    "anti_aging": {"retinol", "peptides", "vitamin_c", "hyaluronic_acid"},
    "oiliness": {"niacinamide", "bha", "retinol"},
    "sensitivity": {"niacinamide", "hyaluronic_acid", "peptides"},
}


# ── Public API ──────────────────────────────────────────────────────

def check_conflicts(ingredients: list) -> dict:
    """Check a list of ingredient strings for conflicts.

    Args:
        ingredients: List of ingredient names as user typed them
                     (e.g. ["Retinol 0.5%", "Vitamin C 20%", "AHA 7%"]).

    Returns:
        {
            "danger": [...],
            "caution": [...],
            "power_pair": [...],
            "unknown": [...],
        }
    """
    # Normalise to canonical keys
    canonical = []
    unknown = []
    for ing in ingredients:
        norm = _normalise_ingredient(ing)
        if norm:
            canonical.append(norm)
        else:
            unknown.append(ing.strip() if ing else "")

    canonical = list(set(canonical))  # deduplicate
    canonical.sort()

    danger = []
    caution = []
    power_pair = []

    # Check all pairs
    for i in range(len(canonical)):
        for j in range(i + 1, len(canonical)):
            a, b = canonical[i], canonical[j]
            pair = (a, b)
            reversed_pair = (b, a)
            entry = CONFLICTS.get(pair) or CONFLICTS.get(reversed_pair)
            if entry is None:
                continue

            item = {
                "ingredients": [a.replace("_", " ").title(), b.replace("_", " ").title()],
                "reason": entry["reason"],
                "fix": entry["fix"],
            }

            level = entry["level"]
            if level == "danger":
                danger.append(item)
            elif level == "caution":
                caution.append(item)
            elif level == "power_pair":
                power_pair.append(item)

    return {
        "danger": danger,
        "caution": caution,
        "power_pair": power_pair,
        "unknown": unknown,
        "all_ingredients": [c.replace("_", " ").title() for c in canonical],
    }


def build_routine(
    ingredients: list,
    conflicts: dict,
    skin_analysis: Optional[dict] = None,
    use_claude: bool = True,
) -> dict:
    """Generate a personalised AM/PM routine that avoids all conflicts.

    Args:
        ingredients:    Raw ingredient list from the user.
        conflicts:      Output of check_conflicts().
        skin_analysis:  Optional dict from Perfect Corp skin analysis
                        (has keys like skin_type, concerns, etc.).

    Returns:
        {
            "am": [...],     # List of ingredient names to use in AM
            "pm": [...],     # List of ingredient names to use in PM
            "alternate": [...],  # Ingredients to use on alternate days
            "advice": "str",  # Natural-language advice string
            "redundant": [...],  # Redundant product suggestions
        }
    """
    canonical = conflicts.get("all_ingredients", [])
    canonical_lower = [c.lower() for c in canonical]

    # ── Try Claude for smart routine generation ──────────────────
    if use_claude and ANTHROPIC_API_KEY:
        claude_routine = _get_claude_routine(ingredients, conflicts, skin_analysis)
        if claude_routine:
            return claude_routine

    # ── Rule-based routine builder ───────────────────────────────

    # Simple classification: which ingredients go AM vs PM
    am_friendly = {"vitamin_c", "niacinamide", "hyaluronic_acid", "peptides", "bha"}
    pm_friendly = {"retinol", "aha", "niacinamide", "hyaluronic_acid", "peptides"}
    alternate_only = {"benzoyl_peroxide", "aha", "bha"}

    # Get dangerous pairs to avoid
    danger_pairs = set()
    for item in conflicts.get("danger", []):
        ings = [i.lower() for i in item["ingredients"]]
        danger_pairs.add(tuple(sorted(ings)))
    caution_pairs = set()
    for item in conflicts.get("caution", []):
        ings = [i.lower() for i in item["ingredients"]]
        caution_pairs.add(tuple(sorted(ings)))

    # Assign each ingredient to a slot
    am = []
    pm = []
    alternate = []

    for ing in canonical_lower:
        ing_key = ing.lower().replace(" ", "_")

        # Danger ingredients that must be separated
        if ing_key in alternate_only:
            alternate.append(ing.title())
            continue

        # Check if it's AM-safe and PM-safe
        can_am = ing_key in am_friendly
        can_pm = ing_key in pm_friendly

        if can_am and can_pm:
            # Check for caution pairs — prefer AM for vitamin_c, PM for others
            if ing_key == "vitamin_c":
                am.append(ing.title())
            else:
                pm.append(ing.title())
        elif can_am:
            am.append(ing.title())
        elif can_pm:
            pm.append(ing.title())
        else:
            # Unclassified — put in whichever slot has fewer
            am.append(ing.title())

    # ── Redundancy detection ─────────────────────────────────────
    redundant = _detect_redundancy(canonical_lower)

    # ── Advice ───────────────────────────────────────────────────
    advice = _build_routine_advice(am, pm, alternate, conflicts, skin_analysis)

    return {
        "am": am,
        "pm": pm,
        "alternate": alternate,
        "advice": advice,
        "redundant": redundant,
    }


def _get_claude_routine(
    ingredients: list,
    conflicts: dict,
    skin_analysis: Optional[dict],
) -> Optional[dict]:
    """Use Claude AI to generate personalised routine advice."""
    skin_info = ""
    if skin_analysis:
        skin_type = skin_analysis.get("skin_type", "unknown")
        concerns = skin_analysis.get("concerns", [])
        skin_info = (
            f"Patient's skin type: {skin_type}. "
            f"Top concerns: {', '.join(concerns) if concerns else 'none detected'}."
        )

    conflict_summary = []
    for level in ("danger", "caution", "power_pair"):
        for item in conflicts.get(level, []):
            conflict_summary.append(
                f"[{level.upper()}] {' + '.join(item['ingredients'])}: {item['reason']}"
            )

    prompt = f"""You are a dermatologist giving concise skincare advice.

{skin_info}

Ingredients being used: {', '.join(ingredients)}

Conflicts detected:
{chr(10).join(conflict_summary) if conflict_summary else 'No conflicts detected.'}

Give a JSON response (pure JSON, no markdown) with exactly these keys:
1. "am" — array of ingredient names to use in the morning (max 4)
2. "pm" — array of ingredient names to use in the evening (max 4)
3. "alternate" — array of ingredients to use on alternate days
4. "advice" — one paragraph of specific, non-generic routine advice (under 60 words)
5. "redundant" — array of ingredient pairs that target the same concern (e.g. "Vitamin C + Brightening Toner")

Be specific. Use the actual ingredient names from the list."""

    import json
    import re

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
    except Exception as exc:
        logger.warning("Claude routine generation failed: %s", exc)

    return None


def _detect_redundancy(canonical_ingredients: list) -> list:
    """Detect redundant ingredient combinations."""
    redundant_pairs = [
        ({"vitamin_c", "aha"}, "Vitamin C + AHA — both target brightening. Use one in AM, one in PM."),
        ({"niacinamide", "vitamin_c"}, "Niacinamide + Vitamin C — both address pigmentation. Separate AM/PM."),
        ({"aha", "bha"}, "AHA + BHA — both are exfoliants. You only need one per routine."),
        ({"retinol", "aha"}, "Retinol + AHA — both promote cell turnover. Use on separate nights."),
    ]

    ing_set = set(canonical_ingredients)
    redundant = []
    for pair, msg in redundant_pairs:
        if pair.issubset(ing_set):
            redundant.append(msg)
    return redundant


def _build_routine_advice(
    am: list,
    pm: list,
    alternate: list,
    conflicts: dict,
    skin_analysis: Optional[dict],
) -> str:
    """Construct a natural-language routine advice string."""
    parts = []

    danger = conflicts.get("danger", [])
    if danger:
        items = " & ".join(danger[0]["ingredients"])
        parts.append(f"⚠️  Critical: avoid mixing {items} — {danger[0]['fix']}.")
    elif conflicts.get("caution"):
        parts.append("💡 Separate your caution-pair ingredients AM/PM for best results.")

    if am:
        parts.append(f"☀️  AM: {' → '.join(am)}")
    if pm:
        parts.append(f"🌙  PM: {' → '.join(pm)}")
    if alternate:
        parts.append(f"🔄  Alternate days: {', '.join(alternate)}")

    if not parts:
        parts.append("Your routine looks compatible! Maintain your current schedule.")

    return " ".join(parts)
