const state = {
  images: [],
  audios: [],
  jobId: null,
  timer: null,
  startedAt: 0,
};

const $ = (id) => document.getElementById(id);
const imgInput = $("imgInput");
const audInput = $("audInput");
const imgDrop = $("imgDrop");
const audDrop = $("audDrop");
const go = $("go");

const IMG_EXT = /\.(jpe?g|png|webp|bmp)$/i;
const AUD_EXT = /\.(mp3|wav|m4a|aac|ogg|flac)$/i;

function mmss(sec) {
  sec = Math.max(0, Math.round(sec));
  const m = Math.floor(sec / 60);
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

function mb(bytes) {
  return (bytes / 1024 / 1024).toFixed(1) + " MB";
}

/* ---------- carga de archivos ---------- */

function addImages(files) {
  for (const file of files) {
    if (!IMG_EXT.test(file.name)) continue;
    state.images.push({ file, url: URL.createObjectURL(file) });
  }
  renderImages();
}

function addAudios(files) {
  for (const file of files) {
    if (!AUD_EXT.test(file.name)) continue;
    const item = { file, url: URL.createObjectURL(file), duration: 0 };
    state.audios.push(item);
    const audio = new Audio(item.url);
    audio.addEventListener("loadedmetadata", () => {
      item.duration = audio.duration || 0;
      renderAudios();
    });
  }
  renderAudios();
}

/* ---------- render ---------- */

function tools(act, i) {
  const wrap = document.createElement("div");
  wrap.className = "tools";
  for (const [a, label] of [["left", "◀"], ["right", "▶"], ["del", "✕"]]) {
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.act = a;
    b.dataset.i = i;
    b.textContent = label;
    b.title = a === "del" ? "Quitar" : (a === "left" ? "Mover antes" : "Mover después");
    wrap.appendChild(b);
  }
  return wrap;
}

function renderImages() {
  const list = $("imgList");
  list.textContent = "";
  state.images.forEach((item, i) => {
    const div = document.createElement("div");
    div.className = "thumb";
    const img = document.createElement("img");
    img.src = item.url;
    img.alt = item.file.name;
    const num = document.createElement("span");
    num.className = "num";
    num.textContent = i + 1;
    div.append(img, num, tools("img", i));
    list.appendChild(div);
  });
  updateHints();
}

function renderAudios() {
  const list = $("audList");
  list.textContent = "";
  state.audios.forEach((item, i) => {
    const div = document.createElement("div");
    div.className = "audio";
    const num = document.createElement("span");
    num.className = "num";
    num.textContent = i + 1;
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = item.file.name;
    name.title = item.file.name;
    const dur = document.createElement("span");
    dur.className = "dur";
    dur.textContent = item.duration ? mmss(item.duration) : "…";
    div.append(num, name, dur, tools("aud", i));
    list.appendChild(div);
  });
  updateHints();
}

/* ---------- estimación ---------- */

function photoSeconds() {
  const n = state.images.length;
  if (!n) return 0;
  const total = Number($("duration").value);
  const trans = Number($("transition").value);
  return (total - 12 + (n + 1) * trans) / n;
}

function updateHints() {
  const n = state.images.length;
  const a = state.audios.length;
  const hint = $("imgHint");
  if (!n) {
    hint.textContent = "Aún no hay fotos.";
    hint.classList.remove("warn");
  } else {
    const ps = photoSeconds();
    hint.textContent = `${n} ${n === 1 ? "foto" : "fotos"} · ≈ ${ps.toFixed(1)} s por foto`;
    hint.classList.toggle("warn", ps < 2.5);
    if (ps < 2.5) hint.textContent += " · sube menos fotos o más duración";
  }
  $("audHint").textContent = a
    ? `${a} ${a === 1 ? "canción" : "canciones"} · se repiten en bucle si hace falta`
    : "Aún no hay música.";
  go.disabled = !(n > 0 && a > 0);
}

/* ---------- eventos de archivos ---------- */

function wireDrop(zone, input, adder) {
  zone.addEventListener("click", () => input.click());
  input.addEventListener("change", () => {
    adder([...input.files]);
    input.value = "";
  });
  zone.addEventListener("dragover", (e) => {
    e.preventDefault();
    zone.classList.add("over");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("over"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("over");
    adder([...e.dataTransfer.files]);
  });
}

wireDrop(imgDrop, imgInput, addImages);
wireDrop(audDrop, audInput, addAudios);

window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => e.preventDefault());

document.addEventListener("click", (e) => {
  const btn = e.target.closest(".tools button");
  if (!btn) return;
  const i = Number(btn.dataset.i);
  const isImg = btn.closest("#imgList");
  const arr = isImg ? state.images : state.audios;
  const act = btn.dataset.act;
  if (act === "del") {
    URL.revokeObjectURL(arr[i].url);
    arr.splice(i, 1);
  } else if (act === "left" && i > 0) {
    [arr[i - 1], arr[i]] = [arr[i], arr[i - 1]];
  } else if (act === "right" && i < arr.length - 1) {
    [arr[i + 1], arr[i]] = [arr[i], arr[i + 1]];
  }
  isImg ? renderImages() : renderAudios();
});

/* ---------- ajustes ---------- */

const duration = $("duration");
duration.addEventListener("input", () => {
  $("durLabel").textContent = mmss(Number(duration.value));
  document.querySelectorAll("#durChips button").forEach((b) => {
    b.classList.toggle("on", Number(b.dataset.sec) === Number(duration.value));
  });
  updateHints();
});

document.querySelectorAll("#durChips button").forEach((b) => {
  b.addEventListener("click", () => {
    duration.value = b.dataset.sec;
    duration.dispatchEvent(new Event("input"));
  });
});

$("transition").addEventListener("input", (e) => {
  $("transLabel").textContent = Number(e.target.value).toFixed(1) + " s";
  updateHints();
});

/* ---------- crear video ---------- */

function showProgress() {
  $("progressBox").classList.remove("hidden");
  $("result").classList.add("hidden");
  $("error").classList.add("hidden");
}

function setProgress(pct, stage) {
  $("bar").style.width = pct + "%";
  $("pct").textContent = Math.floor(pct) + "%";
  if (stage) $("stage").textContent = stage;
}

function tickElapsed() {
  const s = (Date.now() - state.startedAt) / 1000;
  $("elapsed").textContent = "Tiempo: " + mmss(s);
}

go.addEventListener("click", async () => {
  if (!state.images.length || !state.audios.length) return;
  go.disabled = true;
  showProgress();
  setProgress(0, "Subiendo archivos…");
  state.startedAt = Date.now();
  clearInterval(state.timer);
  state.timer = setInterval(tickElapsed, 1000);
  tickElapsed();

  const fd = new FormData();
  state.images.forEach((it) => fd.append("images", it.file, it.file.name));
  state.audios.forEach((it) => fd.append("audios", it.file, it.file.name));
  fd.append("duration", duration.value);
  fd.append("transition", $("transition").value);
  fd.append("style", $("style").value);
  fd.append("resolution", $("resolution").value);
  fd.append("title", $("title").value);
  fd.append("subtitle", $("subtitle").value);
  fd.append("outro_title", $("outro_title").value);
  fd.append("outro_subtitle", $("outro_subtitle").value);

  try {
    const res = await fetch("/api/jobs", { method: "POST", body: fd });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "No se pudo iniciar el render.");
    state.jobId = data.id;
    poll();
  } catch (err) {
    fail(err.message);
  }
});

function fail(message) {
  clearInterval(state.timer);
  $("error").textContent = message;
  $("error").classList.remove("hidden");
  $("stage").textContent = "Error";
  go.disabled = false;
}

async function poll() {
  try {
    const res = await fetch(`/api/jobs/${state.jobId}`);
    if (!res.ok) throw new Error("Se perdió el trabajo.");
    const job = await res.json();

    if (job.status === "done") {
      clearInterval(state.timer);
      setProgress(100, "¡Video listo!");
      const url = `/api/jobs/${state.jobId}/video`;
      $("player").src = url;
      $("download").href = `/api/jobs/${state.jobId}/download`;
      $("result").classList.remove("hidden");
      $("resultInfo").textContent =
        `${mmss(job.duration)} · ${mb(job.size)} · ${job.images} fotos · ${job.audios} audio(s)`;
      go.disabled = false;
      return;
    }
    if (job.status === "error") {
      fail(job.error || "El render falló.");
      return;
    }
    setProgress(job.progress || 0, job.stage || "Generando video…");
    setTimeout(poll, 1000);
  } catch (err) {
    fail(err.message);
  }
}

$("again").addEventListener("click", () => window.location.reload());

updateHints();
