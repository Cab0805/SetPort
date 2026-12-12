"use strict";
const audio = $("audio"),
  canvas = $("wave"),
  ctx = canvas.getContext("2d");
let peaks = [],
  generation = 0,
  trackKey = "",
  loading = false;
const stamp = (n) => Math.floor(n / 60) + ":" + pad(Math.floor(n % 60));
const candidates = () => model.playlist.tracks.map((_, i) => i).filter(canPlay);
function clearDeck() {
  generation++;
  current = -1;
  trackKey = "";
  peaks = [];
  loading = false;
  $("player").hidden = true;
  document.body.classList.remove("hasPlayer");
  audio.pause();
  audio.removeAttribute("src");
  audio.load();
}
function syncDeck() {
  const list = candidates();
  $("listenSet").hidden = !list.length;
  if (!list.length) {
    if (current !== -1) clearDeck();
    return;
  }
  if (!list.includes(current)) cue(list[0], false);
  else if (!model.busy && keyFor(current) !== trackKey) cue(current, false);
  $("prev").disabled = $("next").disabled = list.length < 2;
}
function keyFor(i) {
  return [i, model.manual[i], model.available[i], model.rows[i]?.file, model.result.folder].join("|");
}
function transport() {
  const live = !audio.paused && !audio.ended;
  document.body.classList.toggle("playing", live);
  $("play").replaceChildren(icon(live ? "pause" : "play"));
  $("play").title = live ? "Pausar (espaço)" : "Reproduzir (espaço)";
  $("play").setAttribute("aria-label", live ? "Pausar" : "Reproduzir");
  caption("listenSet", live ? "Pausar" : "Ouvir set", live ? "pause" : "play");
}
async function cue(i, playNow) {
  if (i === current && playNow && trackKey === keyFor(i) && audio.hasAttribute("src"))
    return togglePlay();
  if (!canPlay(i)) return;
  const v = ++generation;
  current = i;
  trackKey = keyFor(i);
  audio.pause();
  audio.removeAttribute("src");
  audio.load();
  peaks = [];
  loading = true;
  const t = model.playlist.tracks[i];
  $("art").replaceChildren(art(t, i));
  $("song").textContent = t.title;
  $("artist").textContent = t.artists.join(", ");
  $("length").textContent = t.ms ? stamp(t.ms / 1000) : "–:––";
  $("elapsed").textContent = "0:00";
  $("seek").value = 0;
  $("player").hidden = false;
  document.body.classList.add("hasPlayer");
  document.querySelectorAll(".trow.current").forEach((row) => row.classList.remove("current"));
  document.querySelector('[data-idx="' + i + '"]')?.classList.add("current");
  transport();
  paint();
  api("peaks", { idx: i })
    .then((res) => {
      if (v === generation) {
        peaks = res.values;
        paint();
      }
    })
    .catch(() => {});
  try {
    const res = await api("listen", { idx: i });
    if (v !== generation) return;
    audio.src = res.url;
    loading = false;
    if (playNow) await audio.play();
  } catch (e) {
    if (v === generation) {
      loading = false;
      notice("Não foi possível tocar a faixa. Confira o arquivo e tente de novo.");
    }
  }
}
async function togglePlay() {
  if (current < 0 || loading) return;
  if (!audio.getAttribute("src") || audio.error) return cueAfterError();
  if (!audio.paused) return audio.pause();
  try {
    await audio.play();
  } catch (e) {
    if (e.name !== "AbortError")
      notice("O navegador não conseguiu tocar o arquivo. Confira a faixa na pasta.");
  }
}
function cueAfterError() {
  const i = current;
  current = -1;
  cue(i, true);
}
function step(delta, loop = true) {
  const list = candidates(),
    index = list.indexOf(current) + delta;
  if (!loop && index >= list.length) {
    transport();
    return;
  }
  if (list.length) cue(list[(index + list.length) % list.length], true);
}
function locate() {
  filter = "all";
  $("query").value = "";
  drawRows();
  document
    .querySelector('[data-idx="' + current + '"]')
    ?.scrollIntoView({
      block: "center",
      behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "instant" : "smooth",
    });
}
function paint() {
  const w = canvas.clientWidth,
    h = canvas.clientHeight;
  if (!w || !h) return;
  const scale = window.devicePixelRatio || 1;
  if (canvas.width !== Math.round(w * scale) || canvas.height !== Math.round(h * scale)) {
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
  }
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const ratio = Number($("seek").value) / 1000,
    max = Math.max(1, ...peaks);
  const cols = Math.floor(w / 3);
  for (let j = 0; j < cols; j++) {
    const sample = peaks[Math.floor((peaks.length * j) / cols)] || 0;
    const height = Math.max(2, Math.round((h - 3) * Math.pow(sample / max, 0.75)));
    ctx.fillStyle = j / cols <= ratio ? "#ff6c41" : "#83848a";
    ctx.fillRect(j * 3, Math.round((h - height) / 2), 2, height);
  }
  ctx.fillStyle = "#ff6337";
  ctx.fillRect(Math.round((w - 2) * ratio), 0, 2, h);
}
new ResizeObserver(paint).observe(canvas);
function time() {
  if (!Number.isFinite(audio.duration)) return;
  $("length").textContent = stamp(audio.duration);
  $("elapsed").textContent = stamp(audio.currentTime);
  $("seek").value = (1000 * audio.currentTime) / audio.duration;
  $("seek").setAttribute("aria-valuetext", stamp(audio.currentTime) + " de " + stamp(audio.duration));
  paint();
}
audio.onloadedmetadata = time;
audio.ontimeupdate = time;
audio.onplay = transport;
audio.onpause = transport;
audio.onended = () => step(1, false);
$("listenSet").onclick = togglePlay;
$("play").onclick = togglePlay;
$("prev").onclick = () => step(-1);
$("next").onclick = () => step(1);
$("locate").onclick = locate;
$("seek").oninput = () => {
  if (Number.isFinite(audio.duration))
    audio.currentTime = (audio.duration * Number($("seek").value)) / 1000;
  time();
};
function gain() {
  const vol = audio.muted ? 0 : audio.volume;
  $("volume").value = vol;
  $("volume").style.setProperty("--level", 100 * vol + "%");
  $("mute").replaceChildren(icon(vol ? "volume" : "muted"));
  $("mute").setAttribute("aria-label", vol ? "Silenciar" : "Ativar áudio");
}
audio.volume = 0.75;
gain();
$("mute").onclick = () => {
  if (!audio.volume) {
    audio.volume = 0.75;
    audio.muted = false;
  } else audio.muted = !audio.muted;
  gain();
};
$("volume").oninput = () => {
  audio.muted = false;
  audio.volume = Number($("volume").value);
  gain();
};
