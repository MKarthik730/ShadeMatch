"""HairID — Feature 3: Hair Type Profiling & Product Matcher

Builds a comprehensive hair profile from Perfect Corp detection results
and generates product recommendations (do's / don'ts / ingredients to look for).
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ── Hair type recommendations ───────────────────────────────────────

HAIR_RECOMMENDATIONS = {
    "straight": {
        "fine": {
            "needs": "Lightweight volume, oil control, no heavy oils",
            "avoid": "Coconut oil, heavy butters, silicone-heavy products",
            "look_for": "Glycerin, aloe vera, rice water, biotin, lightweight mousse",
            "product_types": ["Volumizing shampoo", "Lightweight conditioner", "Dry shampoo", "Root-lifting spray"],
            "routine_tips": "Wash every 2–3 days. Avoid overwashing — fine straight hair gets greasy fast as a rebound.",
        },
        "medium": {
            "needs": "Balanced moisture, heat protection, frizz control",
            "avoid": "Sulfates, drying alcohols, heavy waxes",
            "look_for": "Argan oil, keratin, silk protein, heat protectant",
            "product_types": ["Sulfate-free shampoo", "Smoothing conditioner", "Heat protectant spray", "Light serum"],
            "routine_tips": "Wash every 2–3 days. Use a silk pillowcase to reduce friction.",
        },
        "thick": {
            "needs": "Smoothing, weightless moisture, shine enhancement",
            "avoid": "Clay-based products, protein overload, drying sulfates",
            "look_for": "Shea butter (lightweight), jojoba oil, silk amino acids",
            "product_types": ["Smoothing shampoo", "Rich conditioner", "Leave-in cream", "Shine spray"],
            "routine_tips": "Wash every 3–4 days. Focus conditioner on mid-lengths to ends.",
        },
    },
    "wavy": {
        "fine": {
            "needs": "Lightweight curl definition, volume without weight",
            "avoid": "Heavy creams, coconut oil, butters, non-water-soluble silicones",
            "look_for": "Sea salt, aloe vera, flaxseed, lightweight gel, mousse",
            "product_types": ["Curl-enhancing shampoo", "Lightweight conditioner", "Sea salt spray", "Curl mousse"],
            "routine_tips": "Scrunch while damp — don't brush dry waves. Use a microfiber towel.",
        },
        "medium": {
            "needs": "Frizz control, definition, moisture balance",
            "avoid": "Drying alcohols, sulfates, heavy petrolatum",
            "look_for": "Shea butter, coconut oil (sparingly), glycerin, curl cream",
            "product_types": ["Sulfate-free curl shampoo", "Hydrating conditioner", "Curl cream", "Anti-frizz serum"],
            "routine_tips": "Apply products on soaking wet hair. Plop with a t-shirt for 20 min.",
        },
        "thick": {
            "needs": "Deep moisture, definition, hold without crunch",
            "avoid": "Drying alcohols, protein-heavy products without moisture",
            "look_for": "Butters, oils (argan, jojoba), aloe vera, flaxseed gel",
            "product_types": ["Moisturizing shampoo", "Deep conditioner", "Leave-in cream", "Curl defining gel"],
            "routine_tips": "Use the LOC method (Liquid → Oil → Cream) for maximum moisture retention.",
        },
    },
    "curly": {
        "fine": {
            "needs": "Light moisture, curl memory, no heavy weighing-down",
            "avoid": "Coconut oil, heavy butters, thick creams, petrolatum",
            "look_for": "Aloe vera, flaxseed gel, glycerin, lightweight curl cream",
            "product_types": ["Gentle curl shampoo", "Lightweight conditioner", "Curl activating spray", "Flaxseed gel"],
            "routine_tips": "Wash once a week. Refresh with water + leave-in between washes.",
        },
        "medium": {
            "needs": "Consistent moisture, definition, frizz prevention",
            "avoid": "Sulfates, drying alcohols, protein overload",
            "look_for": "Shea butter, argan oil, aloe vera, marshmallow root, glycerin",
            "product_types": ["Sulfate-free shampoo", "Rich conditioner", "Curl cream", "Styling gel with hold"],
            "routine_tips": "Deep condition every wash day. Sleep with a satin bonnet or silk scarf.",
        },
        "thick": {
            "needs": "Intense moisture, elongation, hold, shine",
            "avoid": "Drying shampoos (no-poo preferred), non-water-soluble silicones",
            "look_for": "Shea butter, mango butter, avocado oil, aloe vera, protein (moderate)",
            "product_types": ["Co-wash", "Deep conditioner", "Heavy curl cream", "Styling butter"],
            "routine_tips": "Section hair before applying products. Use praying hands method for even distribution.",
        },
    },
    "coily": {
        "fine": {
            "needs": "Lightweight hydration, elongation, gentle handling",
            "avoid": "Heavy butters, thick oils, wax, drying alcohols",
            "look_for": "Aloe vera, glycerin, flaxseed gel, marshmallow root, lightweight leave-in",
            "product_types": ["Hydrating co-wash", "Lightweight leave-in", "Flaxseed gel", "Moisture spray"],
            "routine_tips": "Detangle with fingers or a wide-tooth comb while saturated with conditioner.",
        },
        "medium": {
            "needs": "Deep hydration, definition, strength, shine",
            "avoid": "Sulfates, drying alcohols, mineral oil, petrolatum",
            "look_for": "Shea butter, avocado oil, aloe vera, honey, protein (balanced with moisture)",
            "product_types": ["Sulfate-free shampoo", "Deep conditioner", "Butter cream", "Curl defining custard"],
            "routine_tips": "Use the LCO method (Liquid → Cream → Oil) for best moisture retention.",
        },
        "thick": {
            "needs": "Maximum moisture retention, strength, scalp care, elongation",
            "avoid": "Drying shampoos, sulfates, mineral oil, short routines",
            "look_for": "Shea butter, mango butter, Jamaican black castor oil, aloe vera, protein treatments",
            "product_types": ["Co-wash", "Deep conditioner with heat", "Heavy butter", "Oil sealant (jojoba/castor)"],
            "routine_tips": "Protective styles recommended. Deep condition weekly with heat for 30 min.",
        },
    },
}

# ── Frizz level modifiers ───────────────────────────────────────────

FRIZZ_ADVICE = {
    "low": "Your hair cuticles are well-aligned. Focus on maintaining moisture balance with regular conditioning.",
    "medium": "Moderate frizz suggests some cuticle raising. Add a humidity-resistant leave-in and avoid towel-rubbing.",
    "high": "High frizz indicates dry, porous hair. Use a leave-in conditioner daily and seal with a light oil.",
}


def build_hair_profile(
    hair_type: dict,
    frizziness: dict,
    length: Optional[dict] = None,
) -> dict:
    """Build a complete hair profile with product recommendations.

    Args:
        hair_type:    Result dict from /hair-type-detection API.
                      Expected keys: texture (straight/wavy/curly/coily),
                      density (fine/medium/thick).
        frizziness:   Result dict from /hair-frizziness-detection API.
                      Expected key: level (low/medium/high).
        length:       Optional result from /hair-length-detection API.
                      Expected key: category (short/medium/long).

    Returns:
        A profile dict with:
          - texture, density, length, frizz
          - profile_summary (human-readable card)
          - recommended, avoid, look_for, product_types, routine_tips
          - frizz_advice
          - do_not_use (list of things to avoid)
    """
    # Normalise
    texture = _safe_lower(hair_type, "texture")
    density = _safe_lower(hair_type, "density")
    frizz_level = _safe_lower(frizziness, "level")
    length_cat = _safe_lower(length, "category") if length else "unknown"

    # Fallbacks for missing data
    valid_textures = {"straight", "wavy", "curly", "coily"}
    valid_densities = {"fine", "medium", "thick"}
    valid_frizz = {"low", "medium", "high"}

    if texture not in valid_textures:
        texture = "wavy"
    if density not in valid_densities:
        density = "medium"
    if frizz_level not in valid_frizz:
        frizz_level = "medium"

    # Look up recommendations
    recs = HAIR_RECOMMENDATIONS.get(texture, {}).get(density, {})
    if not recs:
        recs = HAIR_RECOMMENDATIONS["wavy"]["medium"]

    # Build summary
    texture_labels = {
        "straight": "Straight (Type 1)",
        "wavy": "Wavy (Type 2)",
        "curly": "Curly (Type 3)",
        "coily": "Coily (Type 4)",
    }
    density_labels = {"fine": "Fine", "medium": "Medium", "thick": "Thick"}
    frizz_labels = {"low": "Low Frizz", "medium": "Medium Frizz", "high": "High Frizz"}

    profile_summary = (
        f"{texture_labels.get(texture, texture.capitalize())} · "
        f"{density_labels.get(density, density.capitalize())} Density · "
        f"{frizz_labels.get(frizz_level, frizz_level.capitalize())}"
    )

    needs = recs.get("needs", "General hair care — keep it simple.")
    avoid_items = recs.get("avoid", "No specific ingredients to avoid.")
    look_for = recs.get("look_for", "Look for gentle, moisturising ingredients.")
    product_types = recs.get("product_types", [])
    routine_tips = recs.get("routine_tips", "Follow a consistent hair care routine.")
    frizz_advice = FRIZZ_ADVICE.get(frizz_level, "")

    # Determine style compatibility
    style_compatibility = _get_style_compatibility(texture, density)

    return {
        "texture": texture,
        "density": density,
        "length": length_cat,
        "frizz": frizz_level,
        "profile_summary": profile_summary,
        "needs": needs,
        "avoid": avoid_items,
        "look_for": look_for,
        "product_types": product_types,
        "routine_tips": routine_tips,
        "frizz_advice": frizz_advice,
        "style_compatibility": style_compatibility,
    }


def _safe_lower(data: Optional[dict], key: str, default: str = "") -> str:
    """Safely extract a lowercased string value from a dict."""
    if data is None:
        return default
    val = data.get(key, default)
    return str(val).lower().strip() if val else default


def _get_style_compatibility(texture: str, density: str) -> list:
    """Return hairstyle types that work well with this hair profile."""
    styles = []

    if texture == "straight":
        styles = [
            {"style": "Long layers", "compatible": True, "note": "Adds movement without losing length"},
            {"style": "Blunt bob", "compatible": True, "note": "Creates a sharp, polished silhouette"},
            {"style": "Curtain bangs", "compatible": True, "note": "Softens face without heavy styling"},
            {"style": "Beach waves (textured)", "compatible": True, "note": "Use a curling wand — holds well with product"},
        ]
    elif texture == "wavy":
        styles = [
            {"style": "Lob with layers", "compatible": True, "note": "Enhances natural wave pattern"},
            {"style": "Shag cut", "compatible": True, "note": "Works beautifully with wavy texture"},
            {"style": "Braids", "compatible": True, "note": "Creates heatless waves when taken out"},
            {"style": "Blunt cut", "compatible": False, "note": "Weighs down waves — avoid"},
        ]
    elif texture == "curly":
        styles = [
            {"style": "DevaCut / curly cut", "compatible": True, "note": "Cut dry for best curl shape"},
            {"style": "Pineapple updo", "compatible": True, "note": "Protects curls overnight"},
            {"style": "Layered curls", "compatible": True, "note": "Removes bulk, enhances definition"},
            {"style": "Straightening", "compatible": False, "note": "Heat damage risk — limit to special occasions"},
        ]
    elif texture == "coily":
        styles = [
            {"style": "Tapered cut / TWA", "compatible": True, "note": "Low maintenance, shapes the face"},
            {"style": "Twist-out / braid-out", "compatible": True, "note": "Defines coil pattern beautifully"},
            {"style": "Protective styles (braids, twists)", "compatible": True, "note": "Retains length, reduces manipulation"},
            {"style": "High tension styles", "compatible": False, "note": "Can cause traction alopecia — avoid"},
        ]

    if density == "fine":
        styles = [s for s in styles if "heavy" not in s.get("note", "").lower()]

    return styles


def get_color_recommendations(undertone: str = "neutral") -> dict:
    """Return hair color suggestions based on skin undertone.

    Args:
        undertone: warm / cool / neutral

    Returns:
        Dict with recommended and avoid colors.
    """
    if undertone == "warm":
        return {
            "best": ["Honey blonde", "Caramel", "Warm brown", "Copper", "Auburn", "Golden blonde"],
            "avoid": ["Ash blonde", "Platinum", "Cool brown", "Blue-black", "Silver"],
            "reason": "Warm skin tones glow with gold, copper, and honey tones. Cool colors can wash you out.",
        }
    elif undertone == "cool":
        return {
            "best": ["Ash blonde", "Platinum", "Cool brown", "Burgundy", "Blue-black", "Icy silver"],
            "avoid": ["Copper", "Honey blonde", "Golden brown", "Warm auburn"],
            "reason": "Cool skin tones shine with ash, silver, and burgundy. Warm hair colors can clash.",
        }
    else:
        return {
            "best": ["Beige blonde", "Mushroom brown", "Rose gold", "Soft black", "Mocha"],
            "avoid": ["Extremely warm or cool tones that are one-dimensional"],
            "reason": "Neutral skin can wear both warm and cool — pick finishes that match your eye color.",
        }
