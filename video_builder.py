"""Motor de render: construye un video de graduación con ffmpeg."""

import os
import subprocess

FPS = 30
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

TRANSITION_STYLES = {
    "llamativo": [
        "fade", "circleopen", "smoothleft", "radial", "dissolve", "slideleft",
        "hblur", "circleclose", "smoothup", "diagtl", "wipeup", "fadegrays",
        "horzopen", "smoothright", "pixelize", "slideup", "diagbr",
        "smoothdown", "fadeblack", "wipeleft",
    ],
    "clasico": [
        "fade", "fadeblack", "dissolve", "smoothleft", "smoothright",
        "fadegrays", "wipeleft", "wiperight", "circleopen", "fade",
    ],
    "suave": ["fade", "dissolve", "fadeblack"],
}

RESOLUTIONS = {"1080": (1920, 1080), "720": (1280, 720)}


def compute_photo_duration(n, total, intro, outro, trans):
    return (total - intro - outro + (n + 1) * trans) / n


def minimum_total(n, intro, outro, trans, min_photo=3.0):
    return intro + outro + n * min_photo + (n + 1) * trans


def probe_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], text=True)
    return float(out.strip())


def _align(seconds):
    return round(seconds * FPS) / FPS


def _font(path):
    return f"fontfile='{path}':" if os.path.exists(path) else ""


def _write_text(path, value):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write((value or "").replace("%", "%%"))
    return path


def _motion(idx, dur):
    nf = max(dur * FPS, 1)
    p = f"(on/{nf:.4f})"
    ease = f"(0.5-0.5*cos(PI*{p}))"
    cx = "iw/2-(iw/zoom/2)"
    cy = "ih/2-(ih/zoom/2)"
    kind = idx % 5
    if kind == 0:
        return f"1+0.13*{ease}", cx, cy
    if kind == 1:
        return f"1.13-0.13*{ease}", cx, cy
    if kind == 2:
        return "1.10", f"(iw-iw/zoom)*{ease}", cy
    if kind == 3:
        return "1.10", f"(iw-iw/zoom)*(1-{ease})", cy
    return "1.10", cx, f"(ih-ih/zoom)*{ease}"


def build_video(images, audios, out_path, opts, workdir,
                progress_cb=None, log_path=None):
    n = len(images)
    total = float(opts["duration"])
    trans = float(opts.get("transition", 1.5))
    intro = float(opts.get("intro", 6.0))
    outro = float(opts.get("outro", 6.0))
    audio_xfade = float(opts.get("crossfade", 5.0))
    style = opts.get("style", "llamativo")
    W, H = RESOLUTIONS.get(str(opts.get("resolution", "1080")),
                           RESOLUTIONS["1080"])
    s = H / 1080.0

    if n == 0:
        raise ValueError("Sube al menos una imagen.")
    if not audios:
        raise ValueError("Sube al menos un audio.")
    if n > 150:
        raise ValueError("Máximo 150 fotos por video.")

    photo_dur = compute_photo_duration(n, total, intro, outro, trans)
    if photo_dur < 2.5:
        need = minimum_total(n, intro, outro, trans)
        raise ValueError(
            f"Con {n} fotos y {total:.0f}s cada foto duraría "
            f"{photo_dur:.1f}s. Usa al menos {need:.0f}s de duración "
            f"o sube menos fotos.")

    transitions = TRANSITION_STYLES.get(style, TRANSITION_STYLES["llamativo"])

    txt = os.path.join(workdir, "txt")
    os.makedirs(txt, exist_ok=True)
    t_title = _write_text(os.path.join(txt, "title.txt"),
                          opts.get("title", "GRADUACIÓN"))
    t_sub = _write_text(os.path.join(txt, "subtitle.txt"),
                        opts.get("subtitle", "PREESCOLAR 2026"))
    t_ot = _write_text(os.path.join(txt, "outro_title.txt"),
                       opts.get("outro_title", "¡FELICIDADES!"))
    t_os = _write_text(os.path.join(txt, "outro_subtitle.txt"),
                       opts.get("outro_subtitle", "Un recuerdo para siempre"))

    def size_for(text, base):
        base = int(base * s)
        if not text:
            return base
        return max(int(base * 14 / max(len(text), 14)), int(base * 0.45))

    fs_title = size_for(opts.get("title", "GRADUACIÓN"), 190)
    fs_sub = int(64 * s)
    fs_ot = size_for(opts.get("outro_title", "¡FELICIDADES!"), 170)
    fs_os = int(58 * s)

    inputs, filters = [], []
    idx = 0

    inputs += ["-f", "lavfi", "-t", f"{intro:.3f}",
               "-i", f"color=c=0x0b1a2b:s={W}x{H}:r={FPS}"]
    filters.append(
        f"[{idx}:v]drawbox=x=0:y=0:w=iw:h=ih:color=0x123a5c@0.55:t=fill,"
        f"drawtext={_font(FONT_BOLD)}textfile='{t_title}':fontcolor=white:fontsize={fs_title}:"
        f"x=(w-text_w)/2:y=(h-text_h)/2-{int(70 * s)}:"
        f"shadowcolor=black@0.6:shadowx={int(6 * s)}:shadowy={int(6 * s)},"
        f"drawtext={_font(FONT_REG)}textfile='{t_sub}':fontcolor=0xE8C66A:fontsize={fs_sub}:"
        f"x=(w-text_w)/2:y=(h-text_h)/2+{int(90 * s)},"
        f"fade=t=in:st=0:d=1.4,"
        f"trim=duration={intro:.3f},setpts=PTS-STARTPTS,fps={FPS},"
        f"format=yuv420p[v0]")
    idx += 1

    for k, img in enumerate(images):
        inputs += ["-framerate", str(FPS), "-loop", "1", "-t",
                   f"{photo_dur:.4f}", "-i", img]
        z, x, y = _motion(k, photo_dur)
        filters.append(
            f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},boxblur=24:2,eq=brightness=-0.12:saturation=1.08"
            f"[bg{k}]")
        filters.append(
            f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
            f"scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuva420p[fg{k}]")
        filters.append(
            f"[bg{k}][fg{k}]overlay=(W-w)/2:(H-h)/2,"
            f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS},"
            f"trim=duration={photo_dur:.4f},setpts=PTS-STARTPTS,"
            f"eq=saturation=1.05,format=yuv420p[v{k + 1}]")
        idx += 1

    inputs += ["-f", "lavfi", "-t", f"{outro:.3f}",
               "-i", f"color=c=0x0b1a2b:s={W}x{H}:r={FPS}"]
    filters.append(
        f"[{idx}:v]drawbox=x=0:y=0:w=iw:h=ih:color=0x123a5c@0.55:t=fill,"
        f"drawtext={_font(FONT_BOLD)}textfile='{t_ot}':fontcolor=white:fontsize={fs_ot}:"
        f"x=(w-text_w)/2:y=(h-text_h)/2-{int(60 * s)}:"
        f"shadowcolor=black@0.6:shadowx={int(6 * s)}:shadowy={int(6 * s)},"
        f"drawtext={_font(FONT_REG)}textfile='{t_os}':fontcolor=0xE8C66A:fontsize={fs_os}:"
        f"x=(w-text_w)/2:y=(h-text_h)/2+{int(80 * s)},"
        f"trim=duration={outro:.3f},setpts=PTS-STARTPTS,fps={FPS},"
        f"format=yuv420p[v{n + 1}]")
    idx += 1

    durs = ([_align(intro)] + [_align(photo_dur)] * n + [_align(outro)])
    last = "[v0]"
    acc = durs[0]
    for i in range(1, len(durs)):
        tr = transitions[(i - 1) % len(transitions)]
        out = f"[x{i}]" if i < len(durs) - 1 else "[vchain]"
        off = round((acc - trans) * FPS) / FPS
        filters.append(
            f"{last}[v{i}]xfade=transition={tr}:duration={trans}:"
            f"offset={off:.3f}{out}")
        acc += durs[i] - trans
        last = out

    filters.append(
        f"{last}tpad=stop_mode=clone:stop_duration=1,"
        f"trim=duration={total:.3f},setpts=PTS-STARTPTS,"
        f"fade=t=out:st={max(total - 2.0, 0):.3f}:d=2,"
        f"format=yuv420p[vout]")

    cur = None
    acc = 0.0
    i = 0
    while cur is None or acc < total + audio_xfade:
        song = audios[i % len(audios)]
        inputs += ["-i", song]
        label = f"[{idx}:a]"
        idx += 1
        if cur is None:
            cur = label
            acc = probe_duration(song)
        else:
            nxt = f"[ax{i}]"
            filters.append(
                f"{cur}{label}acrossfade=d={audio_xfade}:c1=tri:c2=tri{nxt}")
            acc += probe_duration(song) - audio_xfade
            cur = nxt
        i += 1
        if i > 200:
            break
    filters.append(
        f"{cur}atrim=0:{total:.3f},asetpts=N/SR/TB,"
        f"afade=t=in:st=0:d=1.5,afade=t=out:st={max(total - 6, 0):.3f}:d=6,"
        f"aformat=sample_rates=48000:channel_layouts=stereo[aout]")

    gpath = os.path.join(workdir, "filtros.txt")
    with open(gpath, "w", encoding="utf-8") as fh:
        fh.write(";\n".join(filters))

    cmd = ["ffmpeg", "-y", "-hide_banner", "-nostats",
           "-progress", "pipe:1"] + inputs + [
        "-filter_complex_script", gpath,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-r", str(FPS),
        "-movflags", "+faststart", out_path]

    log = open(log_path or os.path.join(workdir, "ffmpeg.log"), "w")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=log, text=True, bufsize=1)
    last_us = 0
    try:
        for line in proc.stdout:
            line = line.strip()
            if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                try:
                    us = int(line.split("=", 1)[1])
                except ValueError:
                    continue
                last_us = max(last_us, us)
                if progress_cb:
                    p = min(last_us / 1e6 / total, 0.99)
                    progress_cb(max(p, 0.0))
        proc.wait()
    finally:
        log.close()

    if proc.returncode != 0:
        tail = ""
        try:
            with open(log_path or os.path.join(workdir, "ffmpeg.log"),
                      encoding="utf-8", errors="replace") as fh:
                tail = "".join(fh.readlines()[-15:])
        except OSError:
            pass
        raise RuntimeError("ffmpeg falló:\n" + tail.strip())

    if progress_cb:
        progress_cb(1.0)
    return {"duration": round(probe_duration(out_path), 2),
            "size": os.path.getsize(out_path),
            "photo_duration": round(photo_dur, 2)}
