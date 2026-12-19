"use strict";
const $ = (id) => document.getElementById(id);
const paths = {
  folder:
    "M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM9 9a3 3 0 1 1 4 3q-1 .5-1 2M12 17v.1",
  link: "M9 15l6-6m-5-2 2-2a5 5 0 1 1 7 7l-2 2m-3 3-2 2a5 5 0 1 1-7-7l2-2",
  arrow: "M4 12h16m-7-7 7 7-7 7",
  x: "M6 6l12 12M6 18 18 6",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Zm0 0v6h6M8 12h8m-8 4h8",
  edit: "M5 15 17 3a2.8 2.8 0 0 1 4 4L9 19l-6 2ZM15 5l4 4",
  download: "M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4",
  search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5",
  sliders:
    "M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z",
  video:
    "M3 5.5Q12 4 21 5.5Q23 12 21 18.5Q12 20 3 18.5Q1 12 3 5.5ZM10 9L15 12L10 15Z",
  paper: "M21 10 11 20a6 6 0 1 1-8-9l9-9a4 4 0 0 1 6 6l-9 9a2 2 0 0 1-3-3l9-9",
  restore: "M3 4v6h6M3 10a9 9 0 1 1 2 8",
  stop: "M5 5h14v14H5Z",
};
Object.assign(paths, {
  disc: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0Zm-8 0a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM5.7 12A6.3 6.3 0 0 1 12 5.7m6.3 6.3a6.3 6.3 0 0 1-6.3 6.3",
  play: "M6.5 4.6Q6.5 3 8 3.8L20 11.1Q21.5 12 20 12.9L8 20.2Q6.5 21 6.5 19.4Z",
  pause: "M5 4h5v16H5ZM14 4h5v16h-5Z",
  next: "M4 5l11 7-11 7ZM17 5h2v14h-2Z",
  prev: "M20 5 9 12l11 7ZM5 5h2v14H5Z",
  volume: "M3 9h4l5-4v14l-5-4H3ZM16 8a6 6 0 0 1 0 8M19 5a10 10 0 0 1 0 14",
  muted: "M3 9h4l5-4v14l-5-4H3Zm13 1 5 5m0-5-5 5",
  check: "M4 12l5 5L20 6",
  ok: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM7.5 12l3 3 6-6",
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 6.5V12l3.5 2",
  select: "M10 4H5a2 2 0 0 0-2 2v13q0 2 2 2h13q2 0 2-2v-7M8 10l4 4L22 4",
  list: "M3 6h14M3 11h10M3 16h6m7-1v-5l5-1m-5 6v2.5a2.5 2.5 0 1 1-2.5-2.5Z",
  bpm: "M2 13h4l3-9 5.5 16 3-10 1 3H22",
  sort: "M5 9l7 7 7-7",
  more: "M5 12h.1m6.9 0h.1m6.9 0h.1",
  folderPlus:
    "M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM9 13h6m-3-3v6",
});
function make(tag, cls, txt) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (txt !== undefined) n.textContent = txt;
  return n;
}
function icon(id) {
  const ns = "http://www.w3.org/2000/svg",
    n = document.createElementNS(ns, "svg"),
    p = document.createElementNS(ns, "path");
  Object.entries({
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": 1.75,
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": "true",
  }).forEach(([k, v]) => n.setAttribute(k, v));
  n.setAttribute("class", "ico " + id);
  p.setAttribute("d", paths[id]);
  n.append(p);
  return n;
}
function caption(id, txt, ic) {
  $(id).replaceChildren(icon(ic), document.createTextNode(txt));
}
document
  .querySelectorAll("[data-icon]")
  .forEach((b) => b.prepend(icon(b.dataset.icon)));
let session = location.hash.slice(1) || sessionStorage.getItem("access") || "";
if (location.hash) {
  sessionStorage.setItem("access", session);
  history.replaceState(null, "", "/");
}
let alertTimer;
let model = null,
  filter = "all",
  mode = "wav",
  interval = null,
  loginTimer = null,
  locked = false;
function notice(msg = "") {
  $("notice").hidden = !msg;
  $("notice").textContent = msg;
  clearTimeout(alertTimer);
  if (msg) alertTimer = setTimeout(() => notice(), 9000);
}
async function api(action, params = {}) {
  const response = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-SetPort": session },
    body: JSON.stringify({ action, ...params }),
  }).catch(() => {
    throw Error("Sessão encerrada. Abra o SetPort novamente pelo executável.");
  });
  const v = await response.json();
  if (!response.ok) throw Error(v.error || "Não foi possível concluir.");
  return v;
}

let selected = null,
  visible = [],
  sort = "pos",
  sign = 1,
  setName = "",
  initialName = "",
  current = -1;
const panelMQ = matchMedia("(max-width:940px)");
function controls() {
  document
    .querySelectorAll("[data-lock]")
    .forEach((b) => (b.disabled = locked || !!model?.busy));
  if (!model?.playlist.own) $("online").disabled = true;
  $("url").disabled = locked || !!model?.busy;
  $("run").disabled =
    locked || !model?.rows.length || (!model.busy && selected?.size === 0);
  $("select").disabled = locked || !!model?.busy || !model?.rows.length;
}
async function act(action, params = {}) {
  if (locked) return;
  locked = true;
  controls();
  notice();
  if (["spotify", "public"].includes(action))
    caption("import", "Importando…", "arrow");
  try {
    const data = await api(action, params);
    if (["csv", "sample", "spotify", "public", "logout"].includes(action)) {
      filter = "all";
      $("query").value = "";
      $("url").value = "";
      toggleImport(false);
      selected = null;
      sort = "pos";
      sign = 1;
      setName = "";
      clearDeck();
      $("reuse").checked = true;

      document.querySelector(".content").scrollTop = 0;
    }
    if (data.playlist) render(data);
    if (action === "public") {
      $("welcome").close();
      $("publicUrl").value = "";
      notice(
        count(data.playlist.tracks.length) +
          " na versão pública. Se faltarem faixas, importe por CSV.",
      );
    }
  } catch (e) {
    if ($("welcome").open) $("feedback").textContent = e.message;
    else notice(e.message);
    collapse();
  } finally {
    locked = false;
    controls();
    if (["spotify", "public"].includes(action))
      caption("import", "Importar", "arrow");
  }
}
const pad = (i) => String(i).padStart(2, "0");
function duration(ms) {
  if (!ms) return "—";
  const sec = Math.round(ms / 1000);
  return sec >= 3600
    ? Math.floor(sec / 3600) + "h " + pad(Math.floor((sec % 3600) / 60)) + "min"
    : Math.floor(sec / 60) + ":" + pad(sec % 60);
}
function external(href, text, cls) {
  const a = make("a", cls, text);
  a.href = href;
  a.target = "_blank";
  a.rel = "noreferrer noopener";
  return a;
}
function spotifyLink(url) {
  try {
    const u = new URL(url);
    return u.origin === "https://open.spotify.com" && u.href;
  } catch {
    return false;
  }
}
function metaIcon(ic, label) {
  const el = make("span");
  el.append(icon(ic), label);
  return el;
}
function count(n) {
  return n + (n === 1 ? " faixa" : " faixas");
}
function render(m) {
  const prev = model;
  if (m.result.folder && m.result.folder !== prev?.result.folder)
    recentSets.unshift([setName || m.playlist.name, m.result.folder]);
  model = m;
  const pl = m.playlist,
    tracks = pl.tracks,
    n = tracks.length;
  if (!pl.own) $("online").checked = false;
  else if (prev && !prev.playlist.own) $("online").checked = true;
  $("onlineHelp").hidden = !!pl.own;
  $("onlineHelp").textContent =
    "Use arquivos locais para playlists sem titularidade confirmada.";
  $("searchHelp").hidden = !pl.own;
  $("connect").querySelector("span").textContent = m.connected
    ? "Desconectar"
    : "Conectar Spotify";
  const origin = $("origin");
  origin.replaceChildren();
  if (spotifyLink(pl.url)) {
    const a = external(pl.url, "");
    const logo = make("img");
    logo.src = "/spotify.svg";
    logo.alt = "Abrir no Spotify";
    a.append(logo);
    a.title = "Playlist no Spotify · " + pl.name;
    origin.append(a);
  }
  origin.append(
    make("span", "", pl.url ? "Playlist" : n ? "Lista local" : "Biblioteca"),
  );
  initialName =
    !/[\p{L}\p{N}]/u.test(pl.name) && (m.linked || pl.matched_sample)
      ? "Set 01"
      : pl.name;
  setName = setName || initialName;
  $("name").textContent = setName;
  $("name").title = setName;
  $("rename").hidden = !n;
  $("workflowHint").textContent = n
    ? "Confira a lista, escolha o formato e prepare o set. A ordem da playlist será preservada."
    : "Importe as faixas. O SetPort encontra o áudio no YouTube.";
  $("restore").hidden = !m.sample || m.linked;
  $("archive").hidden = !m.archive;
  $("reuseLabel").hidden = !Object.keys(m.available).length;
  const times = tracks.reduce((v, t) => v + t.ms, 0),
    bpms = tracks.map((t) => Math.round(t.bpm)).filter(Boolean);
  const stats = $("stats");
  stats.replaceChildren();
  if (n) {
    stats.append(metaIcon("list", count(n)));
    if (times) stats.append(metaIcon("clock", duration(times)));
    if (bpms.length) {
      const min = Math.min(...bpms),
        max = Math.max(...bpms);
      stats.append(
        metaIcon("bpm", (min === max ? min : min + "–" + max) + " BPM"),
      );
    }
  } else stats.textContent = "Cole um link ou abra um CSV para começar.";
  $("folder").textContent = m.destination
    .split(/[\\/]/)
    .filter(Boolean)
    .slice(-2)
    .join("  /  ");
  $("destination").title = m.destination;
  $("destination").setAttribute(
    "aria-label",
    "Alterar pasta de destino · " + m.destination,
  );
  $("libPath").title = m.library;
  $("libPath").textContent = m.library;
  $("libPath").hidden = !m.library;
  caption(
    "library",
    m.library ? "Trocar biblioteca" : "Adicionar biblioteca",
    "folderPlus",
  );
  $("removeLib").hidden = !m.library;
  const done = !!m.result.folder,
    total = m.result.total || m.order.length || n;
  $("open").hidden = !done;
  $("run").classList.toggle("cancel", m.busy);
  $("run").classList.toggle("again", done);
  document.querySelector(".result").hidden = !m.busy && !done && !m.error;
  $("resTitle").textContent = m.busy
    ? "Preparando · " + m.done + " de " + total
    : m.error
      ? "Não foi possível exportar"
      : (m.result.stopped ? "Interrompido" : "Concluído") +
        " · " +
        m.result.ok +
        " de " +
        total +
        " salvas";
  $("detail").textContent = m.busy
    ? m.message
    : m.error || (total - m.result.ok ? "Revise as faixas pendentes." : "");
  $("progress").max = Math.max(total, 1);
  $("progress").value = m.busy ? m.done : m.result.ok || 0;
  $("progress").hidden = !m.busy;
  if (m.error) notice(m.error);
  drawRows();
  controls();
  syncDeck();
  if (interval) clearTimeout(interval);
  if (m.busy) interval = setTimeout(refreshState, 750);
  if (prev?.busy && !m.busy) $("panel").scrollTop = $("panel").scrollHeight;
}
async function refreshState() {
  try {
    render(await api("state"));
  } catch (e) {
    notice(e.message);
    if (model?.busy) interval = setTimeout(refreshState, 1500);
  }
}
function calc() {
  const m = model;
  if (!m) return;
  const list = m.playlist.tracks.filter((t, i) => !selected || selected.has(i));
  const ms = list.reduce((a, t) => a + t.ms, 0);
  const total = $("total");
  total.replaceChildren();
  const approx =
    ms && list.every((t) => t.ms)
      ? (ms / 1000) * (mode === "wav" ? 288000 : 40000)
      : 0;
  total.append(
    make("b", "", count(list.length)),
    make(
      "span",
      "",
      approx
        ? "≈ " +
            (approx > 1e9
              ? (approx / 1e9).toLocaleString("pt-BR", {
                  maximumFractionDigits: 2,
                }) + " GB"
              : Math.ceil(approx / 1e6) + " MB")
        : mode,
    ),
  );
  total.title =
    "Estimativa para áudio estéreo a 48 kHz. A duração e a fonte podem variar.";
  const local = m.playlist.tracks.every(
    (t, i) =>
      (selected && !selected.has(i)) ||
      m.manual[i] ||
      ($("reuse").checked && m.available[i]),
  );
  const label = m.busy
    ? "Parar"
    : !$("online").checked || local
      ? "Exportar set"
      : "Baixar playlist";
  caption("run", label, m.busy ? "stop" : "download");
  $("format").value = mode;
  $("summaryInfo").replaceChildren(
    make(
      "strong",
      "",
      count(list.length) +
        (list.length === 1 ? " selecionada" : " selecionadas"),
    ),
    make(
      "small",
      "",
      [$("folder").textContent, approx ? total.lastChild.textContent : ""]
        .filter(Boolean)
        .join("  ·  "),
    ),
  );
  caption(
    "mobileExport",
    m.busy
      ? "Preparando · " + m.done + "/" + m.order.length
      : m.result.folder
        ? "Ver resultado"
        : "Exportar set",
    "download",
  );
  $("run").disabled =
    locked || !m.rows.length || (!m.busy && selected?.size === 0);
  document.body.classList.toggle("working", m.busy);
}
function findText(s) {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}
function smallButton(label, ic, fn) {
  const b = make("button", "square");
  b.title = label;
  b.setAttribute("aria-label", label);
  b.append(icon(ic));
  b.onclick = fn;
  return b;
}
function art(t, i) {
  const el = make("span", "artwork");
  el.style.setProperty("--h", String((i * 79 + 14) % 360));
  el.append(icon("disc"));
  if (
    /^https:\/\/(?:i\.scdn\.co|image-cdn-(?:ak|fa)\.spotifycdn\.com)\/image\/[a-f0-9]+$/.test(
      t.cover,
    )
  ) {
    const img = make("img");
    img.alt = "";
    img.loading = "lazy";
    img.onerror = () => img.remove();
    img.src = t.cover;
    el.append(img);
  }
  return el;
}
function videoUrl(i) {
  const m = model,
    t = m.playlist.tracks[i],
    row = m.rows[i],
    key = m.videos[i] || t.youtube?.id;
  if (m.manual[i]) return "";
  if (row.source && /^https:\/\/www\.youtube\.com\/watch\?v=/.test(row.source))
    return row.source;
  return key
    ? "https://www.youtube.com/watch?v=" +
        key +
        (t.youtube?.clip && !m.videos[i]
          ? "&t=" + Math.floor(t.youtube.clip[0]) + "s"
          : "")
    : "";
}
function isSaved(i) {
  return (
    model.rows[i].state === "ok" ||
    (!!model.available[i] && model.rows[i].state === "wait")
  );
}
function canPlay(i) {
  return !!(model.available[i] || model.manual[i]);
}
function drawRows() {
  if (!model) return;
  const m = model,
    pl = m.playlist,
    ok = m.rows.filter((r, i) => isSaved(i)).length,
    n = m.rows.length;
  document.querySelectorAll("[data-filter]").forEach((b) => {
    const key = b.dataset.filter;
    b.setAttribute("aria-pressed", String(key === filter));
    b.classList.toggle("active", key === filter);
    b.querySelector("b").textContent = { all: n, ok, todo: n - ok }[key];
  });
  document.querySelectorAll("[data-sort]").forEach((b) => {
    b.querySelector("svg")?.remove();
    const on = b.dataset.sort === sort;
    b.classList.toggle("sorted", on);
    b.classList.toggle("up", sign === 1);
    if (on && sort !== "pos") b.append(icon("sort"));
  });
  const frag = document.createDocumentFragment(),
    q = findText($("query").value.trim()),
    active = document.activeElement?.dataset.focus;
  visible = pl.tracks
    .map((t, i) => i)
    .filter((i) => {
      const t = pl.tracks[i];
      return (
        (filter === "all" || (filter === "ok") === isSaved(i)) &&
        findText(t.title + " " + t.artists.join(" ")).includes(q)
      );
    });
  visible.sort((i, j) => {
    if (sort === "pos") return sign * (i - j);
    const a = pl.tracks[i][sort],
      b = pl.tracks[j][sort];
    if (!a || !b) return Number(!!b) - Number(!!a);
    return sign * (sort === "title" ? a.localeCompare(b, "pt-BR") : a - b);
  });
  visible.forEach((i) => {
    const t = pl.tracks[i],
      row = m.rows[i],
      status = row.state,
      manual = m.manual[i],
      playing = current === i;
    const item = make("div", "trow"),
      track = make("div", "track"),
      actions = make("div", "actions");
    item.dataset.idx = i;
    item.classList.toggle("current", playing);
    const num = make("span", "num", pad(i + 1));
    if (selected) {
      const c = make("input");
      c.type = "checkbox";
      c.checked = selected.has(i);
      c.setAttribute("aria-label", "Selecionar " + t.title);
      c.onchange = () => {
        c.checked ? selected.add(i) : selected.delete(i);
        syncSelection();
      };
      c.dataset.lock = "";
      c.disabled = m.busy || locked;
      num.replaceChildren(c);
    }
    const cover = art(t, i);
    if (canPlay(i)) {
      const listen = smallButton("Ouvir " + t.title, "play", () =>
        cue(i, true),
      );
      listen.className = "listen";
      listen.dataset.focus = "play" + i;
      listen.prepend(cover);
      listen.append(icon("pause"));
      track.append(listen);
    } else track.append(cover);
    const copy = make("div", "copyTrack");
    const title = spotifyLink(t.url)
      ? external(t.url, t.title)
      : make("strong", "", t.title);
    title.title = t.title;
    copy.append(title, make("small", "", t.artists.join(", ")));
    if (manual) copy.append(make("em", "", "Vinculado · " + manual));
    if (m.videos[i] && !isSaved(i))
      copy.append(make("em", "", "Vídeo escolhido"));
    if (row.info && status !== "ok") copy.append(make("em", "warn", row.info));
    track.append(copy);
    const bpm = t.bpm ? Math.round(t.bpm) : "—";
    const link = videoUrl(i);
    const source = link ? external(link, "", "source") : make("span", "source");
    if (link) {
      source.append(icon("video"), "YouTube");
      source.title =
        (row.channel || t.youtube?.channel || "Abrir no YouTube") + " ↗";
    } else
      source.append(
        icon(manual || isSaved(i) ? "folder" : "search"),
        manual || isSaved(i)
          ? "Local"
          : $("online").checked
            ? "Busca"
            : "Biblioteca",
      );
    const busy = m.busy && m.order[m.done] === i;
    const saved = isSaved(i) && !["missing", "error"].includes(status);
    const label = busy
      ? "Em curso"
      : saved
        ? "Salva"
        : {
            missing: "Pendente",
            error: "Erro",
            skip: "Ignorada",
            wait: manual ? "Local" : "Na fila",
          }[status];
    const badge = make(
      "span",
      "state " + (busy ? "busy" : saved ? "ok" : status),
    );
    badge.append(
      icon(
        busy ? "clock" : saved ? "ok" : status === "wait" ? "clock" : "help",
      ),
      label,
    );
    badge.title = row.info || m.available[i] || label;
    if (!t.skip) {
      const b = smallButton("Opções de " + t.title, "more", () =>
        options(t, i),
      );
      b.dataset.lock = "";
      b.dataset.focus = "more" + i;
      b.disabled = m.busy || locked;
      actions.append(b);
    }
    if (busy || status === "error" || status === "missing")
      copy.append(make("em", "", label));
    item.append(
      num,
      track,
      make("span", "measure", bpm),
      make("span", "measure", duration(t.ms)),
      make(
        "span",
        "kind",
        m.available[i] ||
          m.manual[i]?.split(".").pop()?.toUpperCase() ||
          mode.toUpperCase(),
      ),
      source,
      badge,
      actions,
    );
    frag.append(item);
  });
  if (!visible.length) {
    const empty = make("div", "empty");
    empty.append(
      icon(n ? "search" : "list"),
      make(
        "strong",
        "",
        !n
          ? "Importe sua primeira playlist"
          : q
            ? "Nenhuma faixa encontrada"
            : filter === "ok"
              ? "Nenhuma faixa salva"
              : "Tudo salvo",
      ),
    );
    if (n) {
      const reset = make("button", "plain", "Mostrar todas as faixas");
      reset.onclick = () => {
        filter = "all";
        $("query").value = "";
        drawRows();
      };
      empty.append(reset);
    } else {
      empty.append(
        make(
          "p",
          "",
          "Cole o link do Spotify acima ou arraste um arquivo CSV para esta janela.",
        ),
      );
      const start = make("button", "empty-import", "Abrir CSV");
      start.append(icon("arrow"));
      start.onclick = () => $("csv").click();
      empty.append(start);
      const steps = make("ol", "getting-started");
      for (const [title, detail] of [
        ["Importe sua lista", "Spotify ou CSV, na ordem do seu set."],
        [
          "Encontre o áudio",
          "Busca automática no YouTube ou biblioteca local.",
        ],
        ["Exporte para tocar", "WAV ou MP3, com playlist e relatório."],
      ]) {
        const step = make("li");
        step.append(make("strong", "", title), make("p", "", detail));
        steps.append(step);
      }
      empty.append(steps);
      const example = make("button", "plain", "Baixar modelo de CSV");
      example.onclick = () => {
        const a = make("a");
        a.download = "SetPort.csv";
        a.href = URL.createObjectURL(
          new Blob(
            [
              "\uFEFFTítulo;Artista;Duração (ms);BPM\r\nMinha música;Meu artista;180000;124\r\n",
            ],
            { type: "text/csv;charset=utf-8" },
          ),
        );
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      };
      empty.append(example);
    }
    frag.append(empty);
  }
  $("rows").replaceChildren(frag);
  syncSelection();
  if (active)
    document
      .querySelector('[data-focus="' + active + '"]')
      ?.focus({ preventScroll: true });
}
function syncSelection() {
  $("selection").hidden = !selected;
  $("select").setAttribute("aria-pressed", String(!!selected));
  if (selected) {
    const here = visible.filter((i) => selected.has(i)).length;
    $("checkAll").checked = visible.length > 0 && here === visible.length;
    $("checkAll").indeterminate = here > 0 && here < visible.length;
    $("selectionCount").textContent = selected.size
      ? count(selected.size) +
        (selected.size === 1 ? " selecionada" : " selecionadas")
      : "Selecionar visíveis";
  }
  calc();
}
function options(t, i) {
  show(t.title);
  const m = model,
    box = $("dialogBody"),
    row = m.rows[i];
  const line = make(
    "p",
    "",
    t.artists.join(", ") +
      " · " +
      duration(t.ms) +
      (t.bpm ? " · " + Math.round(t.bpm) + " BPM" : ""),
  );
  box.append(line);
  if (row.info || m.available[i])
    box.append(
      make("p", "statusLine", row.info || m.available[i] + " · Arquivo salvo"),
    );
  function choice(id, ic, txt, fn) {
    const btn = make("button", "menuAction");
    btn.id = id;
    btn.append(icon(ic), txt);
    btn.onclick = () => {
      $("modal").close();
      fn();
    };
    box.append(btn);
  }
  if (canPlay(i)) choice("menuPlay", "play", "Ouvir faixa", () => cue(i, true));
  if (m.playlist.own)
    choice("chooseVideo", "video", "Escolher vídeo do YouTube", () =>
      videoDialog(t, i),
    );
  choice(
    "attach",
    m.manual[i] ? "x" : "paper",
    m.manual[i] ? "Desvincular arquivo" : "Vincular arquivo local",
    () => act(m.manual[i] ? "remove" : "pick", { idx: i, kind: "file" }),
  );
  if (videoUrl(i))
    box.append(external(videoUrl(i), "Abrir fonte no YouTube ↗", "link"));
}
function show(title, template) {
  $("heading").textContent = title;
  $("dialogBody").replaceChildren();
  if (template) $("dialogBody").append($(template).content.cloneNode(true));
  $("modal").showModal();
}
function videoDialog(t, i) {
  show(t.title);
  const box = $("dialogBody");
  const help = make("p", "", t.artists.join(", ") + " · " + duration(t.ms));
  const key = model.videos[i] || t.youtube?.id;
  box.append(help);
  if (key) {
    const clip = !model.videos[i] && t.youtube?.clip;
    const video =
      "https://www.youtube.com/watch?v=" +
      key +
      (clip ? "&t=" + Math.floor(clip[0]) + "s" : "");
    box.append(external(video, "Abrir vídeo selecionado ↗", "link"));
    if (clip)
      box.append(
        make(
          "p",
          "",
          "Trecho do programa em " +
            duration(clip[0] * 1000) +
            " · " +
            duration((clip[1] - clip[0]) * 1000) +
            ".",
        ),
      );
  }
  box.append(
    external(
      "https://www.youtube.com/results?search_query=" +
        encodeURIComponent(t.artists[0] + " " + t.title + " audio"),
      "Pesquisar no YouTube ↗",
      "link",
    ),
  );
  const label = make("label", "video-label", "Escolher outro vídeo");
  label.htmlFor = "videoUrl";
  const input = make("input");
  input.id = "videoUrl";
  input.type = "url";
  input.placeholder = "https://www.youtube.com/watch?v=…";
  const confirm = make("button", "primary", "Usar este vídeo");
  confirm.id = "selectVideo";
  const err = make("p", "warn");
  err.id = "videoError";
  err.setAttribute("role", "alert");
  const save = async (url) => {
    try {
      const state = await api("video", { idx: i, url });
      $("online").checked = true;
      $("modal").close();
      render(state);
    } catch (e) {
      err.textContent = e.message;
    }
  };
  confirm.onclick = () =>
    input.value.trim()
      ? save(input.value.trim())
      : (err.textContent = "Cole o link do vídeo.");
  input.onkeydown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      confirm.click();
    }
  };
  box.append(
    label,
    input,
    make(
      "p",
      "",
      "O link manual substitui a busca e usa o vídeo inteiro. Confira a versão antes de baixar.",
    ),
    confirm,
    err,
  );
  if (model.videos[i]) {
    const clear = make("button", "link", "Restaurar seleção automática");
    clear.onclick = () => save("");
    box.append(clear);
  }
}
function login(importAfter = false) {
  show("Conectar Spotify", "login");
  $("client").value = localStorage.getItem("clientId") || "";
  $("copyUri").onclick = async () => {
    try {
      await navigator.clipboard.writeText("http://127.0.0.1:8765/callback");
      $("copyUri").textContent = "Copiado";
    } catch {
      $("loginFeedback").textContent =
        "Selecione o endereço e copie com Ctrl+C.";
    }
  };
  $("authorize").onclick = async () => {
    const client = $("client").value.trim();
    try {
      const r = await api("login", { client });
      localStorage.setItem("clientId", client);
      const a = external(r.url, "Abrir login do Spotify ↗");
      $("loginFeedback").replaceChildren("Aguardando autorização. ", a);
      a.click();
      clearInterval(loginTimer);
      loginTimer = setInterval(async () => {
        try {
          if ((await api("ping")).connected) {
            clearInterval(loginTimer);
            $("modal").close();
            if (importAfter)
              await act("spotify", { url: $("url").value.trim() });
            else await act("state");
          }
        } catch {
          clearInterval(loginTimer);
        }
      }, 1300);
    } catch (e) {
      $("loginFeedback").textContent = e.message;
    }
  };
}
$("close").onclick = () => $("modal").close();
$("modal").onclose = () => clearInterval(loginTimer);
$("connect").onclick = () => (model?.connected ? act("logout") : login());
$("guide").onclick = () => show("Como usar o SetPort", "how");

$("import").onclick = () => {
  notice();
  const url = $("url").value.trim();
  if (
    !/^(https:\/\/open\.spotify\.com\/(intl-[a-zA-Z-]+\/)?playlist\/|spotify:playlist:)[a-zA-Z0-9]{22}\/?([?#].*)?$/.test(
      url,
    )
  ) {
    notice("Cole um link válido de playlist do Spotify.");
    return;
  }
  if (!model) return;
  act(model.connected ? "spotify" : "public", { url });
};
$("enter").onclick = () => $("welcome").close();
$("home").onclick = () => $("welcome").showModal();
$("quickImport").onsubmit = async (e) => {
  e.preventDefault();
  if (locked || !model) return;
  $("feedback").textContent = "Lendo a playlist pública…";
  $("startImport").disabled = true;
  await act("public", { url: $("publicUrl").value.trim() });
  $("startImport").disabled = false;
};
$("welcome").onclose = () => {
  sessionStorage.setItem("entered", "1");
  $("feedback").textContent = "Sem login no Spotify.";
};
if (!sessionStorage.getItem("entered")) $("welcome").showModal();
$("url").onkeydown = (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    $("import").click();
  }
};
$("fromCsv").onclick = () => $("csv").click();

async function upload(f) {
  if (!f || locked || model?.busy) return;
  if (!/\.(csv|tsv)$/i.test(f.name)) {
    notice("Escolha um arquivo CSV ou TSV.");
    return;
  }
  if (f.size > 8 * 1024 * 1024) {
    notice("O limite de importação é 8 MB.");
    return;
  }
  try {
    await act("csv", {
      body: await f.text(),
      name: f.name.replace(/\.(tsv|csv)$/i, ""),
    });
  } catch {
    notice("Não foi possível ler o CSV.");
  }
}
$("csv").onchange = () => {
  upload($("csv").files[0]);
  $("csv").value = "";
};
document.ondragover = (e) => {
  if (e.dataTransfer.types.includes("Files")) {
    e.preventDefault();
    document.body.classList.add("drag");
  }
};
document.ondragleave = (e) => {
  if (!e.relatedTarget) document.body.classList.remove("drag");
};
document.ondrop = (e) => {
  e.preventDefault();
  document.body.classList.remove("drag");
  upload(e.dataTransfer.files[0]);
};
$("notice").onclick = () => notice();
$("restore").onclick = () => act("sample");
$("query").oninput = drawRows;
$("url").oninput = () => notice();
$("rename").onclick = () => {
  show("Renomear set");
  const box = $("dialogBody"),
    input = make("input"),
    btn = make("button", "primary", "Salvar nome");
  input.value = setName;
  input.maxLength = 45;
  input.setAttribute("aria-label", "Nome do set");
  input.id = "setName";
  box.append(
    make("p", "", "Nome da playlist · " + model.playlist.name),
    input,
    make(
      "p",
      "",
      "Esse nome vale para a pasta de exportação nesta sessão. Sua playlist no Spotify continua igual.",
    ),
    btn,
  );
  btn.onclick = () => {
    setName =
      input.value
        .trim()
        .replace(/[<>:"/\\|?*]/g, " ")
        .replace(/\s+/g, " ")
        .trim() || initialName;
    $("modal").close();
    render(model);
  };
  input.onkeydown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      btn.click();
    }
  };
  input.select();
};
$("checkAll").onchange = (e) => {
  visible.forEach((i) =>
    e.target.checked ? selected.add(i) : selected.delete(i),
  );
  drawRows();
};
$("select").onclick = () => {
  selected = selected ? null : new Set();
  drawRows();
};
$("clearSelection").onclick = () => {
  selected = null;
  drawRows();
};
document.querySelectorAll("[data-sort]").forEach(
  (b) =>
    (b.onclick = () => {
      sign = b.dataset.sort === sort ? -sign : 1;
      sort = b.dataset.sort;
      drawRows();
    }),
);
document.querySelectorAll("[data-filter]").forEach(
  (b) =>
    (b.onclick = () => {
      filter = b.dataset.filter;
      drawRows();
    }),
);
for (const id of ["library", "destination"])
  $(id).onclick = () => act("pick", { kind: id });
$("removeLib").onclick = () => act("remove");
for (const id of ["mp3", "wav"])
  $(id).onclick = () => {
    mode = id;
    for (const name of ["mp3", "wav"])
      $(name).setAttribute("aria-pressed", String(mode === name));
    $("fallbackLabel").hidden = mode === "mp3";
    $("formatNote").hidden = mode === "wav";
    drawRows();
  };
$("online").onchange = drawRows;
$("reuse").onchange = calc;
$("run").onclick = async () => {
  if (model.busy) {
    await act("cancel");
    return;
  }
  await act("run", {
    mode,
    name: setName,
    fallback: $("fallback").checked,
    online: $("online").checked,
    reuse: $("reuse").checked,
    selected: selected ? [...selected] : undefined,
  });
  if (model.busy) $("panel").scrollTop = $("panel").scrollHeight;
};
$("open").onclick = () => act("open");
$("archive").onclick = () => act("archive");
const recentSets = [];
$("recent").onclick = () => {
  show("Histórico desta sessão");
  if (!recentSets.length)
    $("dialogBody").append(make("p", "", "Nenhuma exportação nesta sessão."));
  for (const [name, folder] of recentSets)
    $("dialogBody").append(make("strong", "", name), make("p", "", folder));
};
$("libraryTab").onclick = () => {
  $("query").value = "";
  filter = "all";
  drawRows();
  document.querySelector(".content").scrollTop = 0;
};
$("prefs").onclick = () => $("mobileExport").click();
$("format").onchange = () => $($("format").value).click();
function toggleImport(open) {
  $("importBox").hidden = !open;
  $("add").setAttribute("aria-expanded", String(open));
  if (open) $("url").focus();
}
$("add").onclick = () => toggleImport($("importBox").hidden);
document.addEventListener("click", (e) => {
  if (!e.target.closest("#add,#importBox,#modal")) toggleImport(false);
});
function collapse() {
  const shown = document.body.classList.contains("options");
  document.body.classList.remove("options");
  for (const el of document.querySelectorAll("header,.content,footer,.bottom"))
    el.inert = false;
  if (shown) $("mobileExport").focus();
}
$("mobileExport").onclick = () => {
  document.body.classList.add("options");
  for (const el of document.querySelectorAll("header,.content,footer,.bottom"))
    el.inert = true;
  $("closePanel").focus();
};
$("closePanel").onclick = collapse;
$("aside").onclick = (e) => {
  if (e.target === $("aside")) collapse();
};
panelMQ.addEventListener("change", collapse);
document.addEventListener("keydown", (e) => {
  if ($("modal").open || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === "Escape" && document.body.classList.contains("options"))
    return collapse();
  if (document.body.classList.contains("options")) return;
  if (e.key === "Escape" && !$("importBox").hidden) {
    toggleImport(false);
    return $("add").focus();
  }
  if (e.target.matches("input,textarea,select")) return;
  if (e.key === "/") {
    e.preventDefault();
    $("query").focus();
  }
  if (e.code === "Space" && !e.target.matches("button,a") && current >= 0) {
    e.preventDefault();
    togglePlay();
  }
});
setInterval(
  () =>
    api("ping")
      .then((x) => {
        if (model && model.connected && !x.connected) act("state");
      })
      .catch((e) => notice(e.message)),
  25000,
);
window.addEventListener("DOMContentLoaded", () => act("state"));

const small = matchMedia("(max-width:680px)");
function updatePlaceholder() {
  $("url").placeholder = small.matches
    ? "Link do Spotify"
    : "Cole o link de uma playlist do Spotify";
}
small.addEventListener("change", updatePlaceholder);
updatePlaceholder();
