"""
utils.py — Core AI super-resolution engine for Tiniq8K AI.

Strategy (priority order):
  1. Real-ESRGAN (basicsr-based) — best quality if GPU/CPU available
  2. OpenCV DNN super-resolution (EDSR/ESPCN models if present)
  3. Pillow LANCZOS + aggressive multi-pass sharpening (always available)

All paths converge to a clean 8K output PNG.
"""

from __future__ import annotations

import io
import logging
import os
import uuid
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def allowed_file(filename: str, allowed: set) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


def secure_unique_filename(original: str) -> str:
    ext = Path(original).suffix.lower()
    return f"{uuid.uuid4().hex}{ext}"


def pil_to_cv2(img: Image.Image) -> np.ndarray:
    """PIL RGB → OpenCV BGR numpy array."""
    arr = np.array(img.convert("RGB"))
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def cv2_to_pil(arr: np.ndarray) -> Image.Image:
    """OpenCV BGR → PIL RGB."""
    rgb = cv2.cvtColor(arr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


# ---------------------------------------------------------------------------
# Engine 1 — Real-ESRGAN (strongest, optional)
# ---------------------------------------------------------------------------

def _try_realesrgan(img_cv2: np.ndarray, scale: int = 4) -> np.ndarray | None:
    """Attempt Real-ESRGAN upscaling. Returns None if unavailable."""
    try:
        from basicsr.archs.rrdbnet_arch import RRDBNet
        from realesrgan import RealESRGANer

        model = RRDBNet(
            num_in_ch=3, num_out_ch=3, num_feat=64,
            num_block=23, num_grow_ch=32, scale=scale,
        )
        model_path = _find_realesrgan_weights(scale)
        if model_path is None:
            logger.warning("Real-ESRGAN weights not found — skipping.")
            return None

        upsampler = RealESRGANer(
            scale=scale,
            model_path=model_path,
            model=model,
            tile=512,
            tile_pad=10,
            pre_pad=0,
            half=False,
        )
        output, _ = upsampler.enhance(img_cv2, outscale=scale)
        logger.info("Real-ESRGAN %dx upscale succeeded.", scale)
        return output
    except Exception as exc:
        logger.warning("Real-ESRGAN unavailable: %s", exc)
        return None


def _find_realesrgan_weights(scale: int) -> str | None:
    """Locate pre-downloaded Real-ESRGAN weight files."""
    candidates = [
        Path(os.environ.get("REALESRGAN_WEIGHTS_DIR", "weights")),
        Path.home() / ".cache" / "realesrgan",
        Path("models"),
    ]
    filenames = {
        4: ["RealESRGAN_x4plus.pth", "realesrgan-x4plus.pth"],
        2: ["RealESRGAN_x2plus.pth", "realesrgan-x2plus.pth"],
    }
    for directory in candidates:
        for fname in filenames.get(scale, []):
            p = directory / fname
            if p.exists():
                return str(p)
    return None


# ---------------------------------------------------------------------------
# Engine 2 — OpenCV DNN Super-Resolution
# ---------------------------------------------------------------------------

def _try_opencv_dnn(img_cv2: np.ndarray, scale: int = 4) -> np.ndarray | None:
    """Use OpenCV DNN SR (EDSR / ESPCN) if model files present."""
    try:
        sr = cv2.dnn_superres.DnnSuperResImpl_create()
        model_candidates = {
            4: [("EDSR", "EDSR_x4.pb"), ("ESPCN", "ESPCN_x4.pb"), ("LapSRN", "LapSRN_x4.pb")],
            2: [("EDSR", "EDSR_x2.pb"), ("ESPCN", "ESPCN_x2.pb")],
        }
        for algo, fname in model_candidates.get(scale, []):
            paths = [
                Path("models") / fname,
                Path(os.environ.get("OPENCV_SR_MODELS_DIR", "models")) / fname,
            ]
            for p in paths:
                if p.exists():
                    sr.readModel(str(p))
                    sr.setModel(algo.lower(), scale)
                    result = sr.upsample(img_cv2)
                    logger.info("OpenCV DNN SR (%s x%d) succeeded.", algo, scale)
                    return result
        logger.info("OpenCV DNN SR models not found — skipping.")
        return None
    except Exception as exc:
        logger.warning("OpenCV DNN SR failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Engine 3 — Pillow multi-pass LANCZOS + sharpening (always available)
# ---------------------------------------------------------------------------

def _pillow_upscale_pass(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Single LANCZOS upscale pass with adaptive sharpening."""
    # Avoid upscaling by more than 4x in one pass (quality degrades)
    cur_w, cur_h = img.size
    step_w = min(target_w, cur_w * 4)
    step_h = min(target_h, cur_h * 4)
    img = img.resize((step_w, step_h), Image.LANCZOS)
    return img


def _enhance_pil(img: Image.Image, sharpen_strength: float = 2.2) -> Image.Image:
    """Apply sharpness, contrast, and colour enhancement."""
    img = ImageEnhance.Sharpness(img).enhance(sharpen_strength)
    img = ImageEnhance.Contrast(img).enhance(1.08)
    img = ImageEnhance.Color(img).enhance(1.05)
    # Unsharp mask for fine detail
    img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=2))
    return img


def _pillow_to_8k(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Multi-pass LANCZOS upscale to 8K with progressive sharpening."""
    cur_w, cur_h = img.size
    passes = 0
    while cur_w < target_w or cur_h < target_h:
        next_w = min(target_w, cur_w * 4)
        next_h = min(target_h, cur_h * 4)
        img = img.resize((next_w, next_h), Image.LANCZOS)
        img = _enhance_pil(img, sharpen_strength=1.8 + passes * 0.2)
        cur_w, cur_h = img.size
        passes += 1
        if passes >= 5:
            break  # safety cap

    # Final exact resize if still not at target
    if img.size != (target_w, target_h):
        img = img.resize((target_w, target_h), Image.LANCZOS)

    return img


# ---------------------------------------------------------------------------
# Noise Reduction pre-processing
# ---------------------------------------------------------------------------

def _denoise(img_cv2: np.ndarray) -> np.ndarray:
    """Apply fast non-local means denoising before upscaling."""
    try:
        denoised = cv2.fastNlMeansDenoisingColored(img_cv2, None, 6, 6, 7, 21)
        return denoised
    except Exception:
        return img_cv2


def _auto_levels(img: Image.Image) -> Image.Image:
    """Auto white-balance / levels correction."""
    img_arr = np.array(img, dtype=np.float32)
    for c in range(3):
        channel = img_arr[:, :, c]
        lo, hi = np.percentile(channel, 1), np.percentile(channel, 99)
        if hi - lo > 0:
            img_arr[:, :, c] = np.clip((channel - lo) / (hi - lo) * 255, 0, 255)
    return Image.fromarray(img_arr.astype(np.uint8))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def upscale_to_8k(
    input_path: str,
    output_path: str,
    target_w: int = 7680,
    target_h: int = 4320,
) -> Tuple[int, int]:
    """
    Master upscale pipeline.
    Returns (output_width, output_height).
    """
    logger.info("Starting 8K upscale: %s → %s", input_path, output_path)

    # --- Load source ---
    pil_src = Image.open(input_path).convert("RGB")
    src_w, src_h = pil_src.size
    logger.info("Source size: %dx%d", src_w, src_h)

    # Preserve aspect ratio
    src_ratio = src_w / src_h
    tgt_ratio = target_w / target_h
    if src_ratio > tgt_ratio:
        # wider than target
        final_h = target_h
        final_w = int(target_h * src_ratio)
    else:
        final_w = target_w
        final_h = int(target_w / src_ratio)

    # --- Pre-processing ---
    cv2_src = pil_to_cv2(pil_src)
    cv2_src = _denoise(cv2_src)
    pil_src = cv2_to_pil(cv2_src)
    pil_src = _auto_levels(pil_src)

    result_pil: Image.Image | None = None

    # --- Try Real-ESRGAN first ---
    cv2_img = pil_to_cv2(pil_src)
    scale = 4
    esrgan_result = _try_realesrgan(cv2_img, scale=scale)
    if esrgan_result is not None:
        after_esrgan = cv2_to_pil(esrgan_result)
        # If still below 8K, do another pass
        if after_esrgan.width < final_w or after_esrgan.height < final_h:
            esrgan_result2 = _try_realesrgan(esrgan_result, scale=2)
            if esrgan_result2 is not None:
                after_esrgan = cv2_to_pil(esrgan_result2)
        result_pil = after_esrgan

    # --- Try OpenCV DNN if ESRGAN failed ---
    if result_pil is None:
        cv2_img = pil_to_cv2(pil_src)
        dnn_result = _try_opencv_dnn(cv2_img, scale=4)
        if dnn_result is not None:
            result_pil = cv2_to_pil(dnn_result)

    # --- Fallback: Pillow multi-pass ---
    if result_pil is None:
        logger.info("Using Pillow multi-pass LANCZOS fallback.")
        result_pil = _pillow_to_8k(pil_src, final_w, final_h)

    # --- Bring to exact 8K size ---
    if result_pil.size != (final_w, final_h):
        result_pil = result_pil.resize((final_w, final_h), Image.LANCZOS)

    # --- Final sharpening pass ---
    result_pil = _enhance_pil(result_pil, sharpen_strength=1.6)

    # --- Save as maximum-quality PNG ---
    result_pil.save(output_path, format="PNG", optimize=False, compress_level=1)
    out_w, out_h = result_pil.size
    logger.info("8K output saved: %dx%d → %s", out_w, out_h, output_path)
    return out_w, out_h


def get_image_info(path: str) -> dict:
    """Return basic metadata for a given image file."""
    try:
        with Image.open(path) as img:
            w, h = img.size
            size_bytes = os.path.getsize(path)
            return {
                "width": w,
                "height": h,
                "mode": img.mode,
                "format": img.format or Path(path).suffix.upper().lstrip("."),
                "size_bytes": size_bytes,
                "size_mb": round(size_bytes / (1024 * 1024), 2),
            }
    except Exception as exc:
        logger.error("get_image_info failed: %s", exc)
        return {}


def create_thumbnail(src_path: str, thumb_path: str, max_size: int = 800) -> None:
    """Save a web-optimised JPEG thumbnail for preview purposes."""
    with Image.open(src_path).convert("RGB") as img:
        img.thumbnail((max_size, max_size), Image.LANCZOS)
        img.save(thumb_path, format="JPEG", quality=88, optimize=True)
