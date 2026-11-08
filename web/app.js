// LightLingo test-build client. Talks to the FastAPI backend. Shows each stage's own status; never fakes results.
const API = "";
const $ = (id) => document.getElementById(id);
const mic = $("mic");
const statusEl = $("status");

let recorder = null;
let chunks = [];
let lastRequest = null;

function setStatus(text) {
  statusEl.textContent = text || "";
}

function fillSelect(sel, languages, preferred) {
  sel.innerHTML = "";
  for (const l of languages) {
    const opt = document.createElement("option");
    opt.value = l.id;
    opt.textContent = l.name || l.id;
    sel.appendChild(opt);
  }
  if (preferred && languages.some((l) => l.id === preferred)) sel.value = preferred;
}

async function loadLanguages() {
  try {
    const res = await fetch(`${API}/v1/languages`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const languages = data.languages || data;
    fillSelect($("src"), languages, "dag");
    fillSelect($("tgt"), languages, "en");
    mic.disabled = false;
  } catch (e) {
    setStatus("Could not load languages. Check your connection and try again.");
  }
}

function describeStage(name, s) {
  const labels = { ok: "ok", unavailable: "not available", error: "error", skipped: "skipped" };
  const text = labels[s.status] || s.status;
  return `${name.toUpperCase()}: ${text}${s.message ? " (" + s.message + ")" : ""}`;
}

function renderStages(stages) {
  const box = $("stages");
  box.innerHTML = "";
  for (const [name, s] of Object.entries(stages || {})) {
    const row = document.createElement("div");
    row.className = "stage";
    row.textContent = describeStage(name, s);
    box.appendChild(row);
  }
}

async function startRecording(event) {
  event.preventDefault();
  if (recorder) return;
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    setStatus("Recording is not supported in this browser.");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    recorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      recorder = null;
      sendAudio(blob);
    };
    recorder.start();
    mic.classList.add("recording");
    setStatus("");
  } catch (e) {
    setStatus("Microphone permission is needed to talk.");
  }
}

function stopRecording() {
  if (recorder && recorder.state !== "inactive") {
    mic.classList.remove("recording");
    recorder.stop();
  }
}

async function sendAudio(blob) {
  const src = $("src").value;
  const tgt = $("tgt").value;
  if (src === tgt) {
    setStatus("Choose two different languages.");
    return;
  }
  lastRequest = { source_lang: src, target_lang: tgt };
  $("transcript").textContent = "Listening…";
  $("translation").textContent = "";
  $("feedback").hidden = true;
  mic.disabled = true;
  try {
    const form = new FormData();
    form.append("source_lang", src);
    form.append("target_lang", tgt);
    form.append("audio", blob, "speech.webm");
    const res = await fetch(`${API}/v1/speech-translate`, { method: "POST", body: form });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.error?.message || body.detail || `Server returned ${res.status}`);
    }
    const data = await res.json();
    $("transcript").textContent = data.transcript || "No transcript.";
    $("translation").textContent = data.translation || "No translation available.";
    renderStages(data.stages);
    if (data.speech_base64) {
      const player = $("player");
      player.src = `data:audio/wav;base64,${data.speech_base64}`;
      player.hidden = false;
      player.play().catch(() => {});
    } else {
      $("player").hidden = true;
      setStatus("Voice is not available for this language yet. Showing text only.");
    }
    lastRequest.transcript = data.transcript;
    lastRequest.translation = data.translation;
    $("feedback").hidden = false;
  } catch (e) {
    setStatus(`Could not translate: ${e.message}`);
    $("transcript").textContent = "";
  } finally {
    mic.disabled = false;
  }
}

async function sendFeedback(verdict) {
  if (!lastRequest) return;
  // Consent switches are all off here: nothing is kept for training, and audio is not sent with feedback.
  const body = {
    source_lang: lastRequest.source_lang,
    target_lang: lastRequest.target_lang,
    feedback_type: verdict === "yes" ? "other" : "wrong_translation",
    original_text: lastRequest.transcript || null,
    correction: null,
    note: verdict === "yes" ? "Tester marked result as right" : "Tester marked result as wrong",
    consent: { keep_audio: false, use_for_review: false, use_for_training: false },
  };
  try {
    const res = await fetch(`${API}/v1/feedback`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    });
    $("thanks").textContent = res.ok ? "Thanks. Your answer was saved for review." : "Feedback is not available right now.";
  } catch (e) {
    $("thanks").textContent = "Feedback could not be sent. Try again when you are online.";
  }
  $("feedback").querySelectorAll("button").forEach((b) => (b.disabled = true));
}

mic.addEventListener("pointerdown", startRecording);
mic.addEventListener("pointerup", stopRecording);
mic.addEventListener("pointerleave", stopRecording);
mic.addEventListener("pointercancel", stopRecording);
$("yes").addEventListener("click", () => sendFeedback("yes"));
$("no").addEventListener("click", () => sendFeedback("no"));

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}

loadLanguages();
