"""
routes.py — All HTTP route handlers for Tiniq8K AI.
"""

from __future__ import annotations

import logging
import os
import threading
import time
import uuid
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

from app.utils import (
    allowed_file,
    create_thumbnail,
    get_image_info,
    secure_unique_filename,
    upscale_to_8k,
)

logger = logging.getLogger(__name__)
main_bp = Blueprint("main", __name__)

# In-memory job store  {job_id: {status, progress, message, ...}}
_jobs: dict[str, dict] = {}
_jobs_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _job_set(job_id: str, **kwargs) -> None:
    with _jobs_lock:
        _jobs.setdefault(job_id, {}).update(kwargs)


def _job_get(job_id: str) -> dict:
    with _jobs_lock:
        return dict(_jobs.get(job_id, {}))


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

def _run_upscale(job_id: str, input_path: str, output_path: str,
                 thumb_in: str, thumb_out: str,
                 target_w: int, target_h: int) -> None:
    try:
        _job_set(job_id, status="processing", progress=10,
                 message="Rasm tahlil qilinmoqda…")
        time.sleep(0.4)

        _job_set(job_id, progress=25, message="Shovqin tozalanmoqda…")
        time.sleep(0.3)

        _job_set(job_id, progress=40, message="AI modeli ishga tushirilmoqda…")

        out_w, out_h = upscale_to_8k(input_path, output_path, target_w, target_h)

        _job_set(job_id, progress=80, message="Yakuniy qirralar sillanmoqda…")
        create_thumbnail(input_path, thumb_in, max_size=800)
        create_thumbnail(output_path, thumb_out, max_size=800)

        in_info = get_image_info(input_path)
        out_info = get_image_info(output_path)

        _job_set(
            job_id,
            status="done",
            progress=100,
            message="8K masterpiece tayyor!",
            output_filename=Path(output_path).name,
            thumb_in=Path(thumb_in).name,
            thumb_out=Path(thumb_out).name,
            in_info=in_info,
            out_info=out_info,
            out_w=out_w,
            out_h=out_h,
        )
        logger.info("Job %s completed: %dx%d", job_id, out_w, out_h)

    except Exception as exc:
        logger.exception("Job %s failed: %s", job_id, exc)
        _job_set(job_id, status="error", progress=0,
                 message=f"Xatolik yuz berdi: {exc}")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@main_bp.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@main_bp.route("/upload", methods=["POST"])
def upload():
    """Accept uploaded image, kick off background upscale job."""
    if "image" not in request.files:
        return jsonify({"error": "Rasm fayli topilmadi."}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Fayl tanlanmagan."}), 400

    allowed = current_app.config["ALLOWED_EXTENSIONS"]
    if not allowed_file(file.filename, allowed):
        return jsonify({
            "error": f"Noto'g'ri fayl turi. Ruxsat etilganlar: {', '.join(allowed)}"
        }), 400

    # Save upload
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    output_folder = current_app.config["OUTPUT_FOLDER"]
    target_w = current_app.config["TARGET_WIDTH"]
    target_h = current_app.config["TARGET_HEIGHT"]

    unique_name = secure_unique_filename(file.filename)
    input_path = os.path.join(upload_folder, unique_name)
    file.save(input_path)

    # Derive output paths
    stem = Path(unique_name).stem
    output_filename = f"{stem}_8K.png"
    output_path = os.path.join(output_folder, output_filename)
    thumb_in = os.path.join(output_folder, f"{stem}_thumb_in.jpg")
    thumb_out = os.path.join(output_folder, f"{stem}_thumb_out.jpg")

    # Create job
    job_id = uuid.uuid4().hex
    _job_set(job_id, status="queued", progress=0,
             message="Navbatda kutilmoqda…",
             original_filename=file.filename,
             output_filename=output_filename)

    # Launch background thread
    t = threading.Thread(
        target=_run_upscale,
        args=(job_id, input_path, output_path, thumb_in, thumb_out, target_w, target_h),
        daemon=True,
    )
    t.start()

    return jsonify({"job_id": job_id}), 202


@main_bp.route("/status/<job_id>")
def status(job_id: str):
    """Poll job status — returns JSON."""
    job = _job_get(job_id)
    if not job:
        return jsonify({"error": "Job topilmadi."}), 404
    return jsonify(job)


@main_bp.route("/result/<job_id>")
def result(job_id: str):
    """Render result page once job is done."""
    job = _job_get(job_id)
    if not job:
        return render_template("error.html",
                               message="Natija topilmadi yoki muddati tugadi.")
    if job.get("status") != "done":
        return redirect(url_for("main.index"))
    return render_template("result.html", job=job)


@main_bp.route("/download/<filename>")
def download(filename: str):
    """Serve processed 8K output file."""
    output_folder = current_app.config["OUTPUT_FOLDER"]
    safe = secure_filename(filename)
    return send_from_directory(
        output_folder, safe,
        as_attachment=True,
        download_name=safe,
    )


@main_bp.route("/preview/<filename>")
def preview(filename: str):
    """Serve thumbnail previews (JPEG)."""
    output_folder = current_app.config["OUTPUT_FOLDER"]
    safe = secure_filename(filename)
    return send_from_directory(output_folder, safe)


@main_bp.route("/favicon.ico")
def favicon():
    return send_from_directory(
        os.path.join(current_app.root_path, "..", "static", "images"),
        "favicon.ico", mimetype="image/vnd.microsoft.icon"
    )
