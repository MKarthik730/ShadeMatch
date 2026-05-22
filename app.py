"""ShadeMatch — Full-Stack Flask Application

A hackathon submission for DevNetwork AI/ML Hackathon 2026.

Three features:
  1. ShadeMatch    – Skin tone analysis + virtual try-on + undertone verdict
  2. RoutineGuard  – Skincare ingredient conflict detection + routine builder
  3. HairID        – Hair type profiling + product matcher + try-on
"""

import logging
import os

from flask import Flask, render_template, request, jsonify

from config import SECRET_KEY, MAX_CONTENT_LENGTH, TRYON_ENDPOINTS
from services.perfectcorp import run_full_pipeline
from services.shade_engine import get_undertone_verdict
from services.ingredient_engine import check_conflicts, build_routine
from services.hair_engine import build_hair_profile, get_color_recommendations

# ── Logging ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── App factory ──────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


# ══════════════════════════════════════════════════════════════════════
# PAGES
# ══════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    """Landing page with overview of all 3 features."""
    return render_template("index.html")


@app.route("/shade")
def shade():
    """Feature 1: ShadeMatch — Skin tone analysis + try-on."""
    return render_template("shade.html")


@app.route("/routine")
def routine():
    """Feature 2: RoutineGuard — Skincare checker."""
    return render_template("routine.html")


@app.route("/hair")
def hair():
    """Feature 3: HairID — Hair type profiler."""
    return render_template("hair.html")


# ══════════════════════════════════════════════════════════════════════
# FEATURE 1 — SHADE MATCH
# ══════════════════════════════════════════════════════════════════════

@app.route("/api/analyze-skin-tone", methods=["POST"])
def analyze_skin_tone():
    """Upload a photo, run skin-tone analysis, return undertone + depth."""
    try:
        if "photo" not in request.files:
            return jsonify({"error": "No photo file provided"}), 400

        image_bytes = request.files["photo"].read()
        if not image_bytes:
            return jsonify({"error": "Empty photo file"}), 400

        result = run_full_pipeline(
            image_bytes,
            "skin_tone_analysis",
            max_wait=30,
        )

        # Check the task status from the API response
        task_data = result.get("data") or {}
        task_status = task_data.get("task_status", "")
        api_error = task_data.get("error") or ""

        if task_status == "error":
            if api_error == "error_face_position_too_small":
                return jsonify({
                    "status": "error",
                    "code": "face_too_small",
                    "message": (
                        "Your face is too small in the photo. "
                        "Please retake with your face filling more of the frame "
                        "(shoulders to forehead, looking straight at the camera)."
                    ),
                }), 422
            return jsonify({
                "status": "error",
                "code": api_error or "unknown_error",
                "message": f"Analysis failed: {api_error}. Please try with a different photo.",
            }), 422

        # task_status == "success" (or empty if run_full_pipeline unwrapped it)
        if task_status == "success":
            results = task_data.get("results") or {}
        else:
            # run_full_pipeline already unwrapped the result
            results = result

        # Normalise the result keys for the frontend
        undertone = (
            results.get("undertone")
            or results.get("skin_tone", {}).get("undertone")
            or "neutral"
        )
        depth = (
            results.get("depth")
            or results.get("skin_tone", {}).get("depth")
            or "medium"
        )

        return jsonify({
            "undertone": undertone,
            "depth": depth,
            "raw": result,
        })

    except Exception as exc:
        logger.exception("Skin tone analysis failed")
        return jsonify({"error": f"Analysis failed: {str(exc)}"}), 500


@app.route("/api/tryon", methods=["POST"])
def tryon():
    """Apply virtual try-on for a product on the user's photo."""
    try:
        if "photo" not in request.files:
            return jsonify({"error": "No photo file provided"}), 400

        image_bytes = request.files["photo"].read()
        product_type = request.form.get("product_type", "lipstick")
        product_id = request.form.get("product_id", "")

        # Map product type to endpoint key
        endpoint_key = TRYON_ENDPOINTS.get(product_type)
        if not endpoint_key:
            return jsonify({"error": f"Unknown product type: {product_type}"}), 400

        params = {"product_id": product_id} if product_id else {}
        result = run_full_pipeline(image_bytes, endpoint_key, params, max_wait=30)

        image_url = (
            result.get("image_url")
            or result.get("result", {}).get("image_url")
            or ""
        )

        return jsonify({
            "result_image_url": image_url,
            "raw": result,
        })

    except Exception as exc:
        logger.exception("Virtual try-on failed")
        return jsonify({"error": f"Try-on failed: {str(exc)}"}), 500


@app.route("/api/shade-verdict", methods=["POST"])
def shade_verdict():
    """Generate an undertone verdict for a product vs the user's skin."""
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400

        undertone = data.get("undertone", "neutral")
        depth = data.get("depth", "medium")
        product_color = data.get("product_color", "")
        product_type = data.get("product_type", "lipstick")

        if not product_color:
            return jsonify({"error": "product_color is required"}), 400

        verdict = get_undertone_verdict(undertone, depth, product_color, product_type)
        return jsonify({"verdict": verdict})

    except Exception as exc:
        logger.exception("Shade verdict generation failed")
        return jsonify({"error": f"Verdict failed: {str(exc)}"}), 500


# ══════════════════════════════════════════════════════════════════════
# FEATURE 2 — ROUTINE GUARD
# ══════════════════════════════════════════════════════════════════════

@app.route("/api/analyze-skin", methods=["POST"])
def analyze_skin():
    """Upload a photo, run skin analysis, return skin profile."""
    try:
        if "photo" not in request.files:
            return jsonify({"error": "No photo file provided"}), 400

        image_bytes = request.files["photo"].read()
        if not image_bytes:
            return jsonify({"error": "Empty photo file"}), 400

        result = run_full_pipeline(image_bytes, "skin_analysis", max_wait=30)

        # Normalise for the frontend
        skin_type = (
            result.get("skin_type")
            or result.get("skin_profile", {}).get("type")
            or "combination"
        )
        concerns = (
            result.get("concerns")
            or result.get("skin_profile", {}).get("concerns", [])
            or []
        )
        sensitivity = (
            result.get("sensitivity")
            or result.get("skin_profile", {}).get("sensitivity", "medium")
        )

        return jsonify({
            "skin_type": skin_type,
            "concerns": concerns,
            "sensitivity": sensitivity,
            "raw": result,
        })

    except Exception as exc:
        logger.exception("Skin analysis failed")
        return jsonify({"error": f"Skin analysis failed: {str(exc)}"}), 500


@app.route("/api/check-ingredients", methods=["POST"])
def check_ingredients_route():
    """Check ingredient list for conflicts and generate routine."""
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400

        ingredients = data.get("ingredients", [])
        skin_analysis = data.get("skin_analysis", {})

        if not ingredients or not isinstance(ingredients, list):
            return jsonify({"error": "ingredients must be a non-empty list"}), 400

        conflicts = check_conflicts(ingredients)
        routine = build_routine(ingredients, conflicts, skin_analysis)

        return jsonify({
            "conflicts": conflicts,
            "routine": routine,
        })

    except Exception as exc:
        logger.exception("Ingredient check failed")
        return jsonify({"error": f"Ingredient check failed: {str(exc)}"}), 500


# ══════════════════════════════════════════════════════════════════════
# FEATURE 3 — HAIR ID
# ══════════════════════════════════════════════════════════════════════

@app.route("/api/analyze-hair", methods=["POST"])
def analyze_hair():
    """Upload a photo, run hair-type & frizziness detection, return profile."""
    try:
        if "photo" not in request.files:
            return jsonify({"error": "No photo file provided"}), 400

        image_bytes = request.files["photo"].read()
        if not image_bytes:
            return jsonify({"error": "Empty photo file"}), 400

        # Run hair-type detection
        hair_type_result = run_full_pipeline(
            image_bytes, "hair_type_detection", max_wait=30,
        )

        # Run frizziness detection
        frizz_result = run_full_pipeline(
            image_bytes, "hair_frizziness_detection", max_wait=30,
        )

        # Build profile
        profile = build_hair_profile(hair_type_result, frizz_result)

        return jsonify(profile)

    except Exception as exc:
        logger.exception("Hair analysis failed")
        return jsonify({"error": f"Hair analysis failed: {str(exc)}"}), 500


@app.route("/api/hairstyle-sim", methods=["POST"])
def hairstyle_sim():
    """Generate a hairstyle simulation on the user's photo."""
    try:
        if "photo" not in request.files:
            return jsonify({"error": "No photo file provided"}), 400

        image_bytes = request.files["photo"].read()
        style_id = request.form.get("style_id", "")

        params = {"template_id": style_id} if style_id else {}
        result = run_full_pipeline(
            image_bytes, "ai_hairstyle_generator", params, max_wait=30,
        )

        image_url = (
            result.get("image_url")
            or result.get("result", {}).get("image_url")
            or ""
        )

        return jsonify({
            "result_image_url": image_url,
            "raw": result,
        })

    except Exception as exc:
        logger.exception("Hairstyle simulation failed")
        return jsonify({"error": f"Hairstyle simulation failed: {str(exc)}"}), 500


@app.route("/api/hair-color", methods=["POST"])
def hair_color():
    """Try on a hair color on the user's photo."""
    try:
        if "photo" not in request.files:
            return jsonify({"error": "No photo file provided"}), 400

        image_bytes = request.files["photo"].read()
        color_id = request.form.get("color_id", "")
        undertone = request.form.get("undertone", "neutral")

        params = {"color_id": color_id} if color_id else {}
        result = run_full_pipeline(image_bytes, "hair_color", params, max_wait=30)

        image_url = (
            result.get("image_url")
            or result.get("result", {}).get("image_url")
            or ""
        )

        return jsonify({
            "result_image_url": image_url,
            "raw": result,
        })

    except Exception as exc:
        logger.exception("Hair color try-on failed")
        return jsonify({"error": f"Hair color try-on failed: {str(exc)}"}), 500


@app.route("/api/hair-color-suggestions", methods=["POST"])
def hair_color_suggestions():
    """Return hair color suggestions based on skin undertone."""
    try:
        data = request.get_json(force=True) or {}
        undertone = data.get("undertone", "neutral")
        suggestions = get_color_recommendations(undertone)
        return jsonify(suggestions)
    except Exception as exc:
        logger.exception("Hair color suggestions failed")
        return jsonify({"error": str(exc)}), 500


# ══════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ══════════════════════════════════════════════════════════════════════

@app.route("/api/health")
def health():
    """Simple health check endpoint."""
    return jsonify({"status": "ok", "app": "ShadeMatch", "version": "1.0.0"})


# ══════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
