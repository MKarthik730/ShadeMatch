"""Perfect Corp YouCam API Client

Implements the standard 3-step async pattern for all Perfect Corp API calls:
  1. upload_file()    → returns file_id
  2. run_task()       → starts analysis/try-on, returns task_id
  3. poll_result()    → polls until completed, returns result data

Supports all endpoints used by ShadeMatch Features 1–3.

MOCK MODE: When PERFECTCORP_API_KEY is not set, returns realistic
mock data so the UI can be demoed without API keys or internet.
"""

import time
import logging
from typing import Optional

import requests

from config import (
    PERFECTCORP_BASE,
    PERFECTCORP_API_KEY,
    ENDPOINTS,
    MOCK_MODE,
)

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
# MOCK DATA — realistic responses for every endpoint (keyed by endpoint key)
# ══════════════════════════════════════════════════════════════════════

_MOCK_RESPONSES = {
    "skin_tone_analysis": {
        "undertone": "warm",
        "depth": "medium",
        "skin_tone": {
            "undertone": "warm",
            "depth": "medium",
            "confidence": 0.92,
        },
    },
    "skin_analysis": {
        "skin_type": "combination",
        "concerns": ["Pigmentation (moderate)", "Enlarged Pores (mild)", "Oiliness (T-zone)"],
        "sensitivity": "medium",
        "skin_profile": {
            "type": "combination",
            "concerns": ["Pigmentation", "Pores", "Oiliness"],
            "sensitivity": "medium",
            "hydration": 0.65,
            "oiliness": 0.72,
        },
    },
    "hair_type_detection": {
        "texture": "wavy",
        "density": "medium",
        "hair_type": {
            "texture": "wavy",
            "density": "medium",
            "subtype": "2B",
            "confidence": 0.88,
        },
    },
    "hair_frizziness_detection": {
        "level": "medium",
        "score": 0.55,
    },
    "hair_length_detection": {
        "category": "medium",
        "length_cm": 25,
    },
    "ai_hairstyle_generator": {
        "image_url": "https://placehold.co/600x400/C9A84C/0D0D0D?text=Hairstyle+Simulation+%F0%9F%92%81",
    },
    "hair_color": {
        "image_url": "https://placehold.co/600x400/E8B4B8/0D0D0D?text=Hair+Color+Try-On+%F0%9F%92%87",
    },
    "makeup_vto": {
        "image_url": "https://placehold.co/600x400/C9A84C/0D0D0D?text=Lipstick+Try-On+%F0%9F%92%84",
    },
    "ai_clothes": {
        "image_url": "https://placehold.co/600x400/4CAF50/0D0D0D?text=Clothing+Try-On+%F0%9F%91%97",
    },
    "ai_bag": {
        "image_url": "https://placehold.co/600x400/64B5F6/0D0D0D?text=Bag+Try-On+%F0%9F%91%9B",
    },
    "ai_scarf": {
        "image_url": "https://placehold.co/600x400/E8B4B8/0D0D0D?text=Scarf+Try-On+%F0%9F%A7%A3",
    },
    "ai_hat": {
        "image_url": "https://placehold.co/600x400/FFC107/0D0D0D?text=Hat+Try-On+%F0%9F%8E%A9",
    },
}


def _mock_pipeline(endpoint_key: str, params: Optional[dict] = None) -> dict:
    """Return a realistic mock response for the given endpoint key.

    Simulates the full upload → task → poll flow with a ~1 s delay.
    """
    logger.info("[MOCK] Simulating %s with params=%s", endpoint_key, params)
    time.sleep(0.8)  # simulate API latency

    data = _MOCK_RESPONSES.get(endpoint_key)
    if data is None:
        logger.warning("[MOCK] No mock data for %s — returning empty", endpoint_key)
        return {}

    # Return a copy to avoid mutation
    return dict(data)


# ══════════════════════════════════════════════════════════════════════
# REAL API (live network calls)
# ══════════════════════════════════════════════════════════════════════

# ── Auth ─────────────────────────────────────────────────────────────

def get_auth_headers(content_type: str = "application/json") -> dict:
    """Return headers required by the Perfect Corp V2 S2S REST API.

    Args:
        content_type: MIME type for the request body.
                      "application/json" for JSON payloads.
    """
    headers = {
        "Authorization": f"Bearer {PERFECTCORP_API_KEY}",
        "Content-Type": content_type,
    }
    return headers


# ── Step 1: Upload ──────────────────────────────────────────────────

def _detect_image_type(image_bytes: bytes) -> str:
    """Detect whether image bytes are JPEG or PNG based on magic bytes."""
    if len(image_bytes) < 4:
        return "image/png"  # safe default
    # JPEG: starts with FF D8 FF
    if image_bytes[0] == 0xFF and image_bytes[1] == 0xD8 and image_bytes[2] == 0xFF:
        return "image/jpeg"
    # PNG: starts with 89 50 4E 47
    if (
        image_bytes[0] == 0x89
        and image_bytes[1] == 0x50
        and image_bytes[2] == 0x4E
        and image_bytes[3] == 0x47
    ):
        return "image/png"
    return "image/png"  # safe default


def _generate_file_id(content_type: str) -> str:
    """Generate a unique filename for the API upload request.

    Args:
        content_type: MIME type ("image/jpeg" or "image/png") to determine extension.
    """
    import uuid
    ext = "jpg" if content_type == "image/jpeg" else "png"
    return f"shadematch_{uuid.uuid4().hex[:10]}.{ext}"


def upload_file(image_bytes: bytes, file_path: str) -> str:
    """Register a file with the Perfect Corp API and return a file_id.

    The V2 S2S `/file/` endpoints work in two steps:
      1. POST JSON metadata (content type, filename, size) → receives a
         file_id and a pre-signed S3 PUT URL.
      2. PUT the raw image bytes to that pre-signed URL (so the API can
         access the image for analysis).

    Args:
        image_bytes: Raw bytes of the image file (JPEG / PNG).
        file_path:   API file upload path, e.g. '/s2s/v2.0/file/face-attr-analysis'.

    Returns:
        The file_id string to use in subsequent task calls.
    """
    url = f"{PERFECTCORP_BASE}{file_path}"
    headers = get_auth_headers(content_type="application/json")

    content_type = _detect_image_type(image_bytes)
    file_name = _generate_file_id(content_type)

    payload = {
        "files": [
            {
                "content_type": content_type,
                "file_name": file_name,
                "file_size": len(image_bytes),
            }
        ]
    }

    # ── Step 1: Register file metadata ────────────────────────────
    resp = requests.post(url, headers=headers, json=payload)

    if not resp.ok:
        body = resp.text
        logger.error(
            "File registration failed [%s %s]: %s",
            resp.status_code, resp.reason, body[:500],
        )
        resp.raise_for_status()

    data = resp.json()

    # Navigate: { "status": 200, "data": { "files": [{ "file_id": "...", ... }] } }
    try:
        file_info = data["data"]["files"][0]
        file_id = file_info["file_id"]
    except (KeyError, IndexError, TypeError) as exc:
        logger.error("Unexpected upload response structure: %s", data)
        raise ValueError(f"Upload response missing file_id: {data}") from exc

    logger.info("Registered file → file_id=%s", file_id)

    # ── Step 2: Upload image bytes to pre-signed S3 URL ───────────
    try:
        upload_req = file_info["requests"][0]
        put_url = upload_req["url"]
        put_headers = upload_req["headers"]
    except (KeyError, IndexError, TypeError) as exc:
        logger.warning(
            "No pre-signed upload URL in response (may not be required): %s", exc
        )
        return file_id

    logger.info("Uploading %d bytes to S3 pre-signed URL ...", len(image_bytes))
    put_resp = requests.put(put_url, data=image_bytes, headers=put_headers, timeout=120)

    if not put_resp.ok:
        body = put_resp.text
        logger.error(
            "S3 upload failed [%s %s]: %s",
            put_resp.status_code, put_resp.reason, body[:500],
        )
        put_resp.raise_for_status()

    logger.info("Image uploaded to S3 successfully")
    return file_id


# ── Step 2: Start Task ──────────────────────────────────────────────

def run_task(
    file_id: str,
    task_path: str,
    features: Optional[list] = None,
    params: Optional[dict] = None,
) -> str:
    """Start an analysis / try-on task and return a task_id.

    The Perfect Corp V2 S2S task endpoint expects:
      - src_file_id: the file_id from upload_file()
      - features:    array of analysis features to run

    Args:
        file_id:   The file_id returned by upload_file().
        task_path: API task path, e.g. '/s2s/v2.0/task/face-attr-analysis'.
        features:  Feature list for the analysis (e.g. ["face_attr"]).
        params:    Extra parameters (product_id, template_id, etc.).

    Returns:
        The task_id string to poll for completion.
    """
    url = f"{PERFECTCORP_BASE}{task_path}"
    headers = get_auth_headers(content_type="application/json")

    payload = {"src_file_id": file_id}
    if features:
        payload["features"] = features
    if params:
        payload.update(params)

    logger.info(
        "Starting task at %s with src_file_id=%s features=%s",
        url, file_id, features,
    )
    resp = requests.post(url, headers=headers, json=payload)

    if not resp.ok:
        body = resp.text
        logger.error(
            "Task creation failed [%s %s]: %s",
            resp.status_code, resp.reason, body[:1000],
        )
        resp.raise_for_status()

    data = resp.json()
    task_id = data.get("task_id") or data.get("data", {}).get("task_id")
    if not task_id:
        logger.error("Task response missing task_id: %s", data)
        raise ValueError(f"Task creation succeeded but no task_id returned: {data}")
    logger.info("Started task → task_id=%s", task_id)
    return task_id


# ── Step 3: Poll for Result ─────────────────────────────────────────

def poll_result(
    task_id: str,
    task_path: str,
    max_wait: int = 30,
    interval: float = 1.0,
) -> dict:
    """Poll a task endpoint until the result is ready.

    The Perfect Corp V2 S2S task polling endpoint returns:
      {
        "status": 200,
        "data": {
          "task_status": "success" | "error" | "processing",
          "error": "error_code" | None,
          "results": { ... } | None,
        }
      }

    Args:
        task_id:   The task_id returned by run_task().
        task_path: API task path, e.g. '/s2s/v2.0/task/face-attr-analysis'.
        max_wait:  Maximum seconds to wait before raising TimeoutError.
        interval:  Seconds between polls.

    Returns:
        The raw API response dict (caller inspects task_status/error/results).

    Raises:
        TimeoutError: If the task does not complete within max_wait.
    """
    url = f"{PERFECTCORP_BASE}{task_path}/{task_id}"
    headers = get_auth_headers(content_type="application/json")

    for _ in range(int(max_wait / interval)):
        resp = requests.get(url, headers=headers)
        if not resp.ok:
            logger.error(
                "Poll failed [%s %s]: %s",
                resp.status_code, resp.reason, resp.text[:500],
            )
            resp.raise_for_status()

        data = resp.json()
        task_data = data.get("data") or {}
        task_status = task_data.get("task_status", "")

        logger.info(
            "Poll response for task %s: task_status=%s error=%s",
            task_id, task_status, task_data.get("error"),
        )

        if task_status in ("success", "error"):
            return data  # Return the full response — caller handles mapping

        time.sleep(interval)

    raise TimeoutError(
        f"Perfect Corp task {task_id} did not complete within {max_wait}s"
    )


# ══════════════════════════════════════════════════════════════════════
# PUBLIC API — auto-selects real vs mock
# ══════════════════════════════════════════════════════════════════════

def run_full_pipeline(
    image_bytes: bytes,
    endpoint_key: str,
    params: Optional[dict] = None,
    max_wait: int = 30,
) -> dict:
    """Upload an image, start a task, and poll for the result.

    Looks up the correct file and task paths from config.ENDPOINTS
    using the provided endpoint key.

    Automatically uses mock data when MOCK_MODE is enabled (API keys
    are not configured).  The mock returns realistic responses with a
    small simulated delay so the UI loading states are visible.

    This is the standard entry point used by all app.py routes.

    Args:
        image_bytes:  Raw bytes of the image file.
        endpoint_key: Key into config.ENDPOINTS, e.g. 'skin_tone_analysis'.
        params:       Extra parameters for the task payload.
        max_wait:     Maximum seconds to wait for task completion.

    Returns:
        Result dict from the analysis / try-on.
    """
    if MOCK_MODE:
        logger.info("[MOCK] run_full_pipeline called for %s", endpoint_key)
        return _mock_pipeline(endpoint_key, params)

    paths = ENDPOINTS.get(endpoint_key)
    if not paths:
        raise ValueError(f"Unknown endpoint key: {endpoint_key}")

    file_id = upload_file(image_bytes, paths["file"])
    features = paths.get("features")
    task_id = run_task(file_id, paths["task"], features=features, params=params)
    raw = poll_result(task_id, paths["task"], max_wait=max_wait)

    # Unwrap for backward compatibility:
    # - On success, return results directly (existing routes expect this)
    # - On error, return the raw API response (caller inspects for error handling)
    task_data = raw.get("data") or {}
    if task_data.get("task_status") == "error":
        return raw  # pass up for error handling (data.task_status, data.error)
    return task_data.get("results") or raw  # backward compatible
