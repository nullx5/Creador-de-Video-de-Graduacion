#!/usr/bin/env python3
"""App web para crear videos de graduación a partir de fotos y música."""

import os
import queue
import threading
import time
import uuid

from flask import (Flask, abort, jsonify, render_template, request,
                   send_file)

import video_builder as vb

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE, "jobs")
os.makedirs(JOBS_DIR, exist_ok=True)

ALLOWED_IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
ALLOWED_AUD = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 800 * 1024 * 1024
app.json.ensure_ascii = False

jobs = {}
queue_jobs = queue.Queue()


def _worker():
    while True:
        jid = queue_jobs.get()
        job = jobs.get(jid)
        if job is None:
            queue_jobs.task_done()
            continue
        job.update(status="running", stage="Generando video",
                   started=time.time())
        try:
            result = vb.build_video(
                job["images"], job["audios"], job["out"], job["opts"],
                workdir=job["dir"],
                progress_cb=lambda p: job.update(progress=round(p * 100, 1)),
                log_path=os.path.join(job["dir"], "ffmpeg.log"))
            job.update(status="done", progress=100.0, stage="¡Video listo!",
                       **result)
        except Exception as exc:  # noqa: BLE001
            job.update(status="error", stage="Error", error=str(exc))
        finally:
            queue_jobs.task_done()


threading.Thread(target=_worker, daemon=True, name="render-worker").start()


def _ext(filename):
    return os.path.splitext(filename or "")[1].lower()


def _num(name, default, lo, hi):
    try:
        value = float(request.form.get(name, default))
    except (TypeError, ValueError):
        value = default
    return max(lo, min(hi, value))


def _text(name, default, limit=60):
    value = (request.form.get(name) or default).strip()
    return value[:limit] or default


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/jobs")
def create_job():
    images = [f for f in request.files.getlist("images") if f and f.filename]
    audios = [f for f in request.files.getlist("audios") if f and f.filename]

    if not images:
        return jsonify(error="Sube al menos una imagen."), 400
    if not audios:
        return jsonify(error="Sube al menos un audio."), 400
    if len(images) > 150:
        return jsonify(error="Máximo 150 fotos por video."), 400
    for f in images:
        if _ext(f.filename) not in ALLOWED_IMG:
            return jsonify(error=f"Formato de imagen no válido: {f.filename}"), 400
    for f in audios:
        if _ext(f.filename) not in ALLOWED_AUD:
            return jsonify(error=f"Formato de audio no válido: {f.filename}"), 400

    opts = {
        "duration": _num("duration", 360, 20, 1800),
        "transition": _num("transition", 1.5, 0.5, 3.0),
        "intro": 6.0,
        "outro": 6.0,
        "crossfade": 5.0,
        "style": request.form.get("style", "llamativo"),
        "resolution": request.form.get("resolution", "1080"),
        "title": _text("title", "GRADUACIÓN"),
        "subtitle": _text("subtitle", "PREESCOLAR 2026"),
        "outro_title": _text("outro_title", "¡FELICIDADES!"),
        "outro_subtitle": _text("outro_subtitle", "Un recuerdo para siempre"),
    }
    if opts["style"] not in vb.TRANSITION_STYLES:
        opts["style"] = "llamativo"
    if opts["resolution"] not in vb.RESOLUTIONS:
        opts["resolution"] = "1080"

    photo_dur = vb.compute_photo_duration(
        len(images), opts["duration"], opts["intro"], opts["outro"],
        opts["transition"])
    if photo_dur < 2.5:
        need = vb.minimum_total(len(images), opts["intro"], opts["outro"],
                                opts["transition"])
        return jsonify(error=(
            f"Con {len(images)} fotos y {opts['duration']:.0f}s cada foto "
            f"duraría {photo_dur:.1f}s. Usa al menos {need:.0f}s de duración "
            f"o sube menos fotos.")), 400

    jid = uuid.uuid4().hex[:12]
    job_dir = os.path.join(JOBS_DIR, jid)
    img_dir = os.path.join(job_dir, "img")
    aud_dir = os.path.join(job_dir, "aud")
    os.makedirs(img_dir)
    os.makedirs(aud_dir)

    saved_images, saved_audios = [], []
    for i, f in enumerate(images):
        path = os.path.join(img_dir, f"{i:03d}{_ext(f.filename)}")
        f.save(path)
        saved_images.append(path)
    for i, f in enumerate(audios):
        path = os.path.join(aud_dir, f"{i:03d}{_ext(f.filename)}")
        f.save(path)
        saved_audios.append(path)

    job = {
        "id": jid,
        "dir": job_dir,
        "images": saved_images,
        "audios": saved_audios,
        "out": os.path.join(job_dir, "video.mp4"),
        "opts": opts,
        "status": "queued",
        "stage": "En cola",
        "progress": 0.0,
        "created": time.time(),
    }
    jobs[jid] = job
    queue_jobs.put(jid)
    return jsonify(id=jid), 201


@app.get("/api/jobs/<jid>")
def job_status(jid):
    job = jobs.get(jid)
    if job is None:
        abort(404)
    elapsed = time.time() - job["started"] if job.get("started") else 0
    return jsonify(
        id=jid,
        status=job["status"],
        stage=job["stage"],
        progress=job["progress"],
        error=job.get("error"),
        duration=job.get("duration"),
        size=job.get("size"),
        photo_duration=job.get("photo_duration"),
        images=len(job["images"]),
        audios=len(job["audios"]),
        elapsed=round(elapsed, 1),
    )


@app.get("/api/jobs/<jid>/video")
def job_video(jid):
    job = jobs.get(jid)
    if job is None or job["status"] != "done":
        abort(404)
    return send_file(job["out"], mimetype="video/mp4", conditional=True)


@app.get("/api/jobs/<jid>/download")
def job_download(jid):
    job = jobs.get(jid)
    if job is None or job["status"] != "done":
        abort(404)
    return send_file(job["out"], mimetype="video/mp4", as_attachment=True,
                     download_name="video_graduacion.mp4")


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Los archivos superan el límite de 800 MB."), 413


if __name__ == "__main__":
    print("Creador de video: http://localhost:8080")
    app.run(host="127.0.0.1", port=8080, threaded=True, use_reloader=False)
