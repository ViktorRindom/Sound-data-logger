"use strict";

const $ = (id) => document.getElementById(id);
const canvas = $("chart");
const context = canvas.getContext("2d");
const state = {
  samples: [], displayed: [], paused: false, connected: false,
  polling: false, busy: false, clearing: false, generation: 0,
  range: "unknown", frequency: "unknown", weighting: "unknown",
  recordings: [], viewing: null, downloading: false,
  markers: [], prevRecording: null
};
let api;

function message(text, kind = "") {
  $("message").textContent = text;
  $("message").className = kind;
}

function connectionStatus(text, kind = "") {
  $("connection-state").className = `connection-state ${kind}`;
  $("connection-state").lastElementChild.textContent = text;
}

function number(value) {
  return value == null ? "—" : value.toFixed(1).replace(".", ",");
}

function count(value) {
  return value.toLocaleString("da-DK");
}

function statistics(samples) {
  if (!samples.length) return null;
  let min = Infinity, max = -Infinity, sum = 0;
  for (const [, value] of samples) {
    min = Math.min(min, value);
    max = Math.max(max, value);
    sum += value;
  }
  return { min, max, mean: sum / samples.length };
}

const pad2 = (value, width = 2) => String(value).padStart(width, "0");

function clock(timestamp) {
  const date = new Date(timestamp);
  return `${pad2(date.getHours())}:${pad2(date.getMinutes())}:${pad2(date.getSeconds())}`;
}

function drawChart() {
  const rect = canvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * ratio);
  canvas.height = Math.round(rect.height * ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  const w = rect.width, h = rect.height;
  const left = 54, right = 18, top = 36, bottom = 35;
  const width = w - left - right, height = h - top - bottom;
  const samples = state.displayed;
  const stats = statistics(samples);
  context.fillStyle = "#090909";
  context.fillRect(0, 0, w, h);
  let yMin = 30, yMax = 130;
  if (stats) {
    yMin = Math.floor((stats.min - 5) / 10) * 10;
    yMax = Math.ceil((stats.max + 5) / 10) * 10;
    if (yMax - yMin < 20) { yMin -= 10; yMax += 10; }
  }
  const end = samples.length ? samples[samples.length - 1][0] : Date.now();
  const start = samples.length ? Math.min(samples[0][0], end - 10000) : end - 10000;
  const x = (t) => left + ((t - start) / (end - start)) * width;
  const y = (v) => top + (1 - (v - yMin) / (yMax - yMin)) * height;
  context.font = "11px Segoe UI, sans-serif";
  context.lineWidth = 1;
  context.setLineDash([2, 4]);
  context.strokeStyle = "#393939";
  context.fillStyle = "#999999";
  for (let i = 0; i <= 5; i++) {
    const py = top + height * i / 5;
    context.beginPath(); context.moveTo(left, py); context.lineTo(w - right, py); context.stroke();
    context.textAlign = "right";
    context.fillText((yMax - (yMax - yMin) * i / 5).toFixed(0), left - 9, py + 4);
  }
  for (let i = 0; i <= 10; i++) {
    const px = left + width * i / 10;
    context.beginPath(); context.moveTo(px, top); context.lineTo(px, h - bottom); context.stroke();
    if (i % 2 === 0) {
      context.textAlign = i === 0 ? "left" : i === 10 ? "right" : "center";
      context.fillText(clock(start + (end - start) * i / 10), px, h - 13);
    }
  }
  context.setLineDash([]);
  context.textAlign = "left";
  context.fillStyle = "#aaaaaa";
  context.fillText("dB", 12, 19);
  if (stats) {
    context.fillStyle = "#c5c5c5";
    context.fillText(
      `Min ${number(stats.min)}   Max ${number(stats.max)}   Mean ${number(stats.mean)} dB (not Leq)`,
      left, 20
    );
    // Hatch the time regions with UNDER/OVER (unreliable) readings:
    // amber "\" = UNDER, red "/" = OVER.
    const unreliableRuns = [];
    let currentRun = null;
    samples.forEach((sample, index) => {
      const flag = sample[2] || 0;
      if (flag) {
        if (!currentRun || currentRun.flag !== flag) {
          if (currentRun) unreliableRuns.push(currentRun);
          currentRun = { flag, first: index, last: index };
        } else {
          currentRun.last = index;
        }
      } else if (currentRun) {
        unreliableRuns.push(currentRun);
        currentRun = null;
      }
    });
    if (currentRun) unreliableRuns.push(currentRun);
    if (unreliableRuns.length) {
      context.save();
      for (const run of unreliableRuns) {
        const under = run.flag === 1;
        context.strokeStyle = under ? "rgba(255, 178, 100, 0.25)" : "rgba(242, 123, 114, 0.3)";
        const x0 = x(samples[Math.max(0, run.first - 1)][0]);
        const x1 = Math.max(x(samples[Math.min(samples.length - 1, run.last + 1)][0]), x0 + 2);
        context.save();
        context.beginPath();
        context.rect(x0, top, x1 - x0, height);
        context.clip();
        context.beginPath();
        for (let px = x0 - height; px < x1; px += 7) {
          if (under) {
            context.moveTo(px, top);
            context.lineTo(px + height, top + height);
          } else {
            context.moveTo(px, top + height);
            context.lineTo(px + height, top);
          }
        }
        context.stroke();
        context.restore();
      }
      context.restore();
      const parts = [];
      if (unreliableRuns.some((run) => run.flag === 1)) parts.push("amber = UNDER");
      if (unreliableRuns.some((run) => run.flag === 2)) parts.push("red = OVER");
      context.fillStyle = "#c29b70";
      context.textAlign = "right";
      context.fillText(`Hatched: ${parts.join(" · ")} — readings may be unreliable`, w - right, 20);
      context.textAlign = "left";
    }
    context.strokeStyle = "#53cbff";
    context.lineWidth = 1.8;
    context.beginPath();
    samples.forEach(([t, value], index) => {
      if (index === 0) context.moveTo(x(t), y(value));
      else context.lineTo(x(t), y(value));
    });
    context.stroke();
    const last = samples[samples.length - 1];
    context.fillStyle = "#84e1ff";
    context.beginPath(); context.arc(x(last[0]), y(last[1]), 3, 0, 2 * Math.PI); context.fill();
  }
  // Recording start/stop markers (live timeline only).
  for (const [t, started] of state.markers) {
    if (t < start || t > end) continue;
    const px = x(t);
    context.strokeStyle = "#ff5f55";
    context.setLineDash([5, 4]);
    context.beginPath(); context.moveTo(px, top); context.lineTo(px, top + height); context.stroke();
    context.setLineDash([]);
    context.fillStyle = "#ff8f87";
    context.font = "10px Segoe UI, sans-serif";
    context.textAlign = "left";
    context.fillText(started ? "● REC" : "■ REC stop", px + 4, top + 12);
    context.font = "11px Segoe UI, sans-serif";
  }
}

function refreshDisplay() {
  const stats = statistics(state.displayed);
  $("min").textContent = stats ? number(stats.min) : "—";
  $("max").textContent = stats ? number(stats.max) : "—";
  $("mean").textContent = stats ? number(stats.mean) : "—";
  $("count").textContent = count(state.displayed.length);
  $("empty").hidden = state.displayed.length > 0;
  drawChart();
}

function measurementImage() {
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(rect.width, 760);
  const height = rect.height;
  const ratio = window.devicePixelRatio || 1;
  const image = document.createElement("canvas");
  image.width = Math.round(width * ratio);
  image.height = Math.round((height + 174) * ratio);
  const ctx = image.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.fillStyle = "#111111";
  ctx.fillRect(0, 0, width, height + 174);
  ctx.fillStyle = "#999999";
  ctx.font = "bold 10px Segoe UI, sans-serif";
  ctx.fillText("MEASUREMENT VIEW", 16, 20);
  ctx.fillStyle = "#e0e0e0";
  ctx.font = "600 20px Segoe UI, sans-serif";
  ctx.fillText("Sound level / time", 16, 45);
  ctx.drawImage(canvas, 0, 58, width, height);
  if (!state.displayed.length) {
    ctx.fillStyle = "#c4c4c4";
    ctx.font = "14px Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Waiting for measurements", width / 2, 58 + height / 2);
    ctx.textAlign = "left";
  }
  const panelTop = height + 72;
  ctx.fillStyle = "#202020";
  ctx.fillRect(0, panelTop, width, 88);
  const stats = statistics(state.displayed);
  const metrics = [
    ["MEASUREMENTS", "Displayed readings"],
    ["MINIMUM", stats ? `${number(stats.min)} dB` : "—"],
    ["MAXIMUM", stats ? `${number(stats.max)} dB` : "—"],
    ["ARITHMETIC MEAN", stats ? `${number(stats.mean)} dB` : "—"],
    ["READINGS", `${count(state.displayed.length)} samples`],
  ];
  const column = width / metrics.length;
  metrics.forEach(([label, value], index) => {
    const x = index * column + 16;
    if (index) {
      ctx.fillStyle = "#404040";
      ctx.fillRect(index * column, panelTop + 18, 1, 52);
    }
    ctx.fillStyle = "#aaaaaa";
    ctx.font = "bold 10px Segoe UI, sans-serif";
    ctx.fillText(label, x, panelTop + 31);
    ctx.fillStyle = index ? "#eeeeee" : "#aaaaaa";
    ctx.font = index ? "600 16px Segoe UI, sans-serif" : "11px Segoe UI, sans-serif";
    ctx.fillText(value, x, panelTop + 58);
  });
  return image.toDataURL("image/png");
}

let feedbackTimer;
function toast(text, kind = "") {
  const feedback = $("copy-feedback");
  clearTimeout(feedbackTimer);
  feedback.textContent = text;
  feedback.className = `copy-feedback${kind === true ? " error" : kind === "warning" ? " warning" : ""}`;
  feedback.hidden = false;
  if (kind !== true) {
    feedbackTimer = setTimeout(() => { feedback.hidden = true; }, kind === "warning" ? 12000 : 4000);
  }
}

function renderRecordings() {
  const list = $("recordings");
  list.replaceChildren();
  list.hidden = state.recordings.length === 0;
  state.recordings.forEach((recording, index) => {
    const item = document.createElement("button");
    item.className = "recording-item";
    item.title = "View this recording in the plot; press Resume to return to live readings";
    const title = document.createElement("strong");
    title.textContent = recording.start || "Unknown start time";
    const detail = document.createElement("span");
    detail.textContent = `${count(recording.samples.length)} samples · dB${recording.weighting} · every ${recording.interval_seconds}s`;
    item.append(title, detail);
    item.addEventListener("click", () => viewRecording(index));
    list.append(item);
  });
}

function viewRecording(index) {
  const recording = state.recordings[index];
  state.paused = true;
  state.viewing = recording.start || "from the meter";
  state.displayed = recording.samples.slice();
  refreshDisplay();
  updateControls();
  message(`Viewing recording ${state.viewing}. Press Resume for live readings.`);
}

const SETTING_CONTROLS = ["frequency_weighting", "time_weighting", "mode", "level_range"];

function updateSegmented(name, value, adjusting, connected) {
  const group = $(`ctl-${name}`);
  group.classList.toggle("busy", adjusting === name);
  for (const button of group.querySelectorAll("button")) {
    button.classList.toggle("active", connected && button.dataset.value === String(value));
    button.disabled = !connected || adjusting !== null;
  }
}

async function applySetting(name, value) {
  try {
    const result = await api.set_setting(name, value);
    if (result.error) toast(`Could not change the setting: ${result.error}`, true);
  } catch (error) {
    toast(`Could not change the setting: ${error}`, true);
  }
  poll();
}

function updateControls() {
  $("connect").textContent = state.connected ? "Disconnect" : "Connect";
  $("connect").title = state.connected
    ? "Close the connection to the meter; plotted readings stay on screen"
    : "Open a connection to the meter on the selected port";
  $("connect").disabled = state.busy || (!state.connected && !$("port").value);
  $("port").disabled = state.connected || state.busy;
  $("refresh").disabled = state.connected || state.busy;
  $("pause").disabled = !state.connected && !state.paused;
  $("pause").title = state.paused
    ? "Show the readings buffered while paused and continue live plotting"
    : "Freeze the plot; new readings keep buffering in the background";
  $("pause-label").textContent = state.paused ? "Resume" : "Pause";
  $("icon-pause").toggleAttribute("hidden", state.paused);
  $("icon-play").toggleAttribute("hidden", !state.paused);
  $("download").disabled = !state.connected || state.downloading;
}

async function refreshPorts() {
  try {
    const result = await api.get_ports();
    if (result.error) { message(result.error, "error"); return; }
    const previous = $("port").value;
    $("port").replaceChildren();
    if (!result.ports.length) {
      $("port").add(new Option("No ports found", ""));
    } else {
      for (const port of result.ports) {
        $("port").add(new Option(`${port.device} — ${port.description}`, port.device));
      }
      if (result.ports.some((port) => port.device === previous)) $("port").value = previous;
    }
    updateControls();
  } catch (error) {
    message(`Could not list ports: ${error}`, "error");
  }
}

async function poll() {
  if (state.polling || state.clearing || state.busy) return;
  state.polling = true;
  const generation = state.generation;
  try {
    const update = await api.get_updates();
    if (generation !== state.generation) return;
    state.connected = update.connected;
    state.range = update.range;
    state.frequency = update.frequency;
    state.weighting = update.weighting;
    $("range").textContent = !update.connected || update.range === "unknown" ? "Unknown" : update.range;
    $("range").className = update.connected && ["UNDER", "OVER"].includes(update.range) ? "warning" : "";
    if (update.samples.length) {
      for (const sample of update.samples) state.samples.push(sample);
      $("current").textContent = number(state.samples[state.samples.length - 1][1]);
      if (!state.paused) { state.displayed = state.samples.slice(); refreshDisplay(); }
    }
    state.downloading = update.downloading;
    if (update.connected && update.recording !== null) {
      if (state.prevRecording !== null && update.recording !== state.prevRecording) {
        state.markers.push([Date.now(), update.recording ? 1 : 0]);
        if (!state.paused) drawChart();
      }
      state.prevRecording = update.recording;
    } else if (!update.connected) {
      state.prevRecording = null;
    }
    for (const name of SETTING_CONTROLS) {
      updateSegmented(name, update[name === "frequency_weighting" ? "frequency" : name === "time_weighting" ? "weighting" : name], update.adjusting, update.connected);
    }
    $("record-label").textContent = update.connected && update.recording ? "Stop recording" : "Start recording";
    $("record").classList.toggle("recording", update.connected && update.recording === true);
    $("record").disabled = !update.connected || update.adjusting !== null;
    $("poweroff").disabled = !update.connected || update.adjusting !== null;
    $("memory-note").hidden = !(update.connected && update.memory_full === true);
    $("battery").hidden = !(update.connected && update.battery_low === true);
    if (update.setting_applied) toast("Meter setting updated.");
    if (update.setting_error) toast(update.setting_error, true);
    if (update.powered_off) toast("The meter has powered off.");
    if (update.clock_warning) toast(`The meter's clock is off by about ${update.clock_warning} min, so its recordings get wrong timestamps. To set it: hold SETUP while powering the meter on (see README).`, "warning");
    if (update.download_error) toast(`Could not load recordings: ${update.download_error}`, true);
    if (update.recordings) {
      state.recordings = update.recordings;
      renderRecordings();
      toast(update.recordings.length
        ? `Loaded ${update.recordings.length} recording${update.recordings.length === 1 ? "" : "s"} from the meter.`
        : "The meter has no stored recordings.");
    }
    if (update.error) {
      connectionStatus("Connection error", "error");
      message(`Meter error: ${update.error}`, "error");
    } else if (update.connected && update.downloading) {
      connectionStatus("Loading recordings", "connected");
      message("Loading recordings from the meter…");
    } else if (update.connected && update.waiting) {
      connectionStatus("Waiting for data", "error");
      message("No readings for 5 seconds. Check the meter and press SETUP while it is on.", "warning");
    } else if (update.connected && !update.has_reading) {
      connectionStatus("Waiting for data");
      message("Connected. Waiting for the first display reading.");
    } else if (update.connected) {
      connectionStatus(state.paused ? "Paused · buffering" : "Connected", "connected");
      message(state.paused && state.viewing
        ? `Viewing recording ${state.viewing}. Press Resume for live readings.`
        : ["UNDER", "OVER"].includes(update.range)
          ? `Meter reports ${update.range}. Adjust LEVEL; readings outside the selected range are unreliable.`
          : state.paused
            ? "Plot paused. New readings are buffered until Resume."
            : "Receiving live display readings.",
        !(state.paused && state.viewing) && ["UNDER", "OVER"].includes(update.range) ? "warning" : "");
    } else {
      connectionStatus("Disconnected");
    }
    if (!update.connected) $("current").textContent = "—";
    updateControls();
  } catch (error) {
    connectionStatus("Application error", "error");
    message(`Could not read meter status: ${error}`, "error");
  } finally {
    state.polling = false;
  }
}

$("port").addEventListener("change", updateControls);
$("refresh").addEventListener("click", refreshPorts);
$("connect").addEventListener("click", async () => {
  state.busy = true;
  state.generation++;
  updateControls();
  try {
    const result = state.connected ? await api.disconnect() : await api.connect($("port").value);
    if (result.error) message(`Connection failed: ${result.error}`, "error");
    else {
      state.connected = !state.connected;
      if (!state.connected) message("Disconnected. Plotted readings remain until cleared.");
    }
  } catch (error) {
    message(`Connection failed: ${error}`, "error");
  } finally {
    state.busy = false;
    updateControls();
    poll();
  }
});
$("pause").addEventListener("click", () => {
  state.paused = !state.paused;
  if (!state.paused) {
    state.viewing = null;
    state.displayed = state.samples.slice();
    refreshDisplay();
  }
  updateControls();
  poll();
});
$("clear").addEventListener("click", async () => {
  state.clearing = true;
  state.generation++;
  state.samples = [];
  state.displayed = [];
  state.markers = [];
  $("current").textContent = "—";
  refreshDisplay();
  try {
    const result = await api.clear_pending();
    if (result.error) message(`Could not clear pending readings: ${result.error}`, "error");
  } catch (error) {
    message(`Could not clear pending readings: ${error}`, "error");
  } finally {
    state.clearing = false;
    poll();
  }
});
$("save").addEventListener("click", async () => {
  try {
    const result = await api.save_plot(canvas.toDataURL("image/png"));
    if (result.error) message(`Could not save plot: ${result.error}`, "error");
    else if (result.ok) message("Plot saved as PNG.");
  } catch (error) {
    message(`Could not save plot: ${error}`, "error");
  }
});
for (const name of SETTING_CONTROLS) {
  for (const button of $(`ctl-${name}`).querySelectorAll("button")) {
    button.disabled = true;
    button.addEventListener("click", () => applySetting(name, name === "recording" ? button.dataset.value === "true" : button.dataset.value));
  }
}
$("record").addEventListener("click", () => applySetting("recording", !$("record").classList.contains("recording")));
$("poweroff").addEventListener("click", async () => {
  if (!window.confirm("Power off the meter?")) return;
  try {
    const result = await api.power_off();
    if (result.error) toast(`Could not power off: ${result.error}`, true);
    else toast("Powering off the meter…");
  } catch (error) {
    toast(`Could not power off: ${error}`, true);
  }
});
$("download").addEventListener("click", async () => {
  try {
    const result = await api.download_recordings();
    if (result.error) toast(`Could not load recordings: ${result.error}`, true);
    else {
      state.downloading = true;
      updateControls();
    }
  } catch (error) {
    toast(`Could not load recordings: ${error}`, true);
  }
});
function csvContent() {
  const lines = ["timestamp;sound_level_db"];
  for (const [t, value] of state.displayed) {
    const d = new Date(t);
    lines.push(`${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())},${pad2(d.getMilliseconds(), 3)};${value.toFixed(1).replace(".", ",")}`);
  }
  return lines.join("\r\n") + "\r\n";
}

$("csv").addEventListener("click", async () => {
  if (!state.displayed.length) {
    toast("Nothing to export yet.", true);
    return;
  }
  try {
    const result = await api.save_csv(csvContent());
    if (result.error) toast(`Could not export CSV: ${result.error}`, true);
    else if (result.ok) toast(`Exported ${count(state.displayed.length)} readings as CSV.`);
  } catch (error) {
    toast(`Could not export CSV: ${error}`, true);
  }
});
$("copy").addEventListener("click", async () => {
  $("copy").disabled = true;
  try {
    const result = await api.copy_plot(measurementImage());
    if (result.error) toast(`Could not copy image: ${result.error}`, true);
    else if (result.ok) toast("Plot and measurements copied to clipboard.");
    else toast("Could not copy image: no confirmation received.", true);
  } catch (error) {
    toast(`Could not copy image: ${error}`, true);
  } finally {
    $("copy").disabled = false;
  }
});
window.addEventListener("resize", drawChart);
window.addEventListener("pywebviewready", () => {
  api = window.pywebview.api;
  refreshPorts();
  poll();
  setInterval(poll, 250);
});
refreshDisplay();
