"use strict";

const $ = (id) => document.getElementById(id);
let modelId = null;
let resultsCsv = null;
let busy = false;
let demoFlowsSelected = false;

const resetWalkthrough = () => TrainingFlow.reset();

function showTrainingDetails(result) {
  if (!result.report || !Array.isArray(result.report.stages) ||
      result.report.stages.some((stage) => !stage.lesson)) {
    resetWalkthrough();
    message("Baseline trained. Restart the server to enable the training flow.");
    return;
  }
  TrainingFlow.show(result.report);
}

$("replay-training").addEventListener("click", () => TrainingFlow.replay());

function message(text, isError = false) {
  $("message").textContent = text;
  $("message").classList.toggle("error", isError);
}

function controls() {
  $("baseline-file").disabled = busy;
  $("generate-demo").disabled = busy;
  $("flows-file").disabled = busy;
  $("contamination").disabled = busy;
  $("train-button").disabled = busy;
  $("score-button").disabled = busy || !modelId;
  $("download").disabled = busy || resultsCsv === null;
}

function clearResults() {
  resultsCsv = null;
  $("total-count").textContent = "—";
  $("flagged-count").textContent = "—";
  $("flag-rate").textContent = "—";
  $("results-badge").textContent = "AWAITING DATA";
  $("table-description").textContent = "Results will appear after analysis.";
  $("results-body").replaceChildren();
  $("empty-state").hidden = false;
  $("table-wrap").hidden = true;
  controls();
}

function setBusy(value) {
  busy = value;
  controls();
}

async function postFile(url, data) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "X-EdgeGuard": "1" },
    body: data,
  });
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(result.error || "The request failed.");
    error.status = response.status;
    throw error;
  }
  return result;
}

function fileName(input, label, fallback) {
  $(label).textContent = $(input).files[0]?.name || fallback;
}

$("baseline-file").addEventListener("change", () => {
  fileName("baseline-file", "baseline-name", "Choose baseline CSV");
  modelId = null;
  $("training-status").textContent = "NOT TRAINED";
  $("training-status").classList.remove("ready");
  $("scoring-status").textContent = "WAITING";
  resetWalkthrough();
  clearResults();
  message("");
});

$("contamination").addEventListener("input", () => {
  if (!modelId) return;
  modelId = null;
  $("training-status").textContent = "NOT TRAINED";
  $("training-status").classList.remove("ready");
  $("scoring-status").textContent = "WAITING";
  resetWalkthrough();
  clearResults();
  message("Threshold changed. Train the baseline again.");
});

$("flows-file").addEventListener("change", () => {
  demoFlowsSelected = false;
  fileName("flows-file", "flows-name", "Choose flows CSV");
  $("scoring-status").textContent = modelId ? "READY" : "WAITING";
  clearResults();
  message("");
});

$("generate-demo").addEventListener("click", async () => {
  if (($("baseline-file").files.length || $("flows-file").files.length || modelId) &&
      !window.confirm("Replace the selected files and clear the current model and results?")) return;
  setBusy(true);
  message("Generating synthetic demo data…");
  try {
    const demo = await postFile("/api/demo", new FormData());
    if (typeof demo.baseline !== "string" || typeof demo.flows !== "string") {
      throw new Error("The server returned invalid demo data.");
    }
    for (const [id, name, content] of [
      ["baseline-file", "demo-baseline.csv", demo.baseline],
      ["flows-file", "demo-flows.csv", demo.flows],
    ]) {
      const files = new DataTransfer();
      files.items.add(new File([content], name, { type: "text/csv" }));
      $(id).files = files.files;
      $(id).dispatchEvent(new Event("change"));
    }
    demoFlowsSelected = true;
    message("Synthetic demo files selected in memory: train the baseline, then analyze the new flows. Three flows have planted unusual patterns.");
  } catch (error) {
    message(error.message || "Unable to generate demo data.", true);
  } finally {
    setBusy(false);
  }
});

$("train-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  modelId = null;
  $("training-status").textContent = "TRAINING";
  $("training-status").classList.remove("ready");
  $("scoring-status").textContent = "WAITING";
  resetWalkthrough();
  clearResults();
  setBusy(true);
  TrainingFlow.begin();
  $("train-form").setAttribute("aria-busy", "true");
  $("train-label").textContent = "Training baseline…";
  $("train-arrow").hidden = true;
  $("train-spinner").hidden = false;
  $("training-progress").hidden = false;
  message("Training your baseline…");
  try {
    const result = await postFile("/api/train", data);
    modelId = result.model_id;
    $("training-status").textContent = "TRAINED";
    $("training-status").classList.add("ready");
    $("scoring-status").textContent = "READY";
    const next = $("flows-file").files.length ? "Analyze the selected flows." : "Choose a separate file to analyze.";
    message(`Baseline trained on ${result.train_count.toLocaleString()} flows; ${result.validation_count.toLocaleString()} held out for validation. ${next}`);
    showTrainingDetails(result);
  } catch (error) {
    $("training-status").textContent = "NOT TRAINED";
    resetWalkthrough();
    message(error.message || "Unable to train the baseline.", true);
  } finally {
    $("train-form").removeAttribute("aria-busy");
    $("train-label").textContent = "Train baseline";
    $("train-arrow").hidden = false;
    $("train-spinner").hidden = true;
    $("training-progress").hidden = true;
    setBusy(false);
  }
});

function cell(row, text, className) {
  const td = document.createElement("td");
  if (className) td.className = className;
  td.textContent = text;
  row.appendChild(td);
}

function renderResults(result) {
  $("total-count").textContent = result.total.toLocaleString();
  $("flagged-count").textContent = result.flagged.toLocaleString();
  $("flag-rate").textContent = `${(100 * result.flagged / result.total).toFixed(1)}%`;
  $("results-badge").textContent = "ANALYSIS COMPLETE";
  $("table-description").textContent = `Showing ${result.preview.length.toLocaleString()} of ${result.total.toLocaleString()} flows, flagged first.`;
  if (demoFlowsSelected) {
    $("table-description").textContent += " Planted patterns are highlighted separately from model status; detection is not guaranteed.";
  }
  const body = $("results-body");
  body.replaceChildren();
  for (const item of result.preview) {
    const flow = item.row;
    const row = document.createElement("tr");
    cell(row, flow.flow_id || `Row ${item.number}`, "flow-id");
    if (demoFlowsSelected && flow.simulated_pattern) {
      row.classList.add("demo-row");
      const label = document.createElement("span");
      label.className = "demo-pattern";
      label.textContent = `Planted: ${flow.simulated_pattern}`;
      row.firstElementChild.appendChild(label);
    }
    cell(row, `${flow.duration_seconds} s`);
    cell(row, flow.total_bytes);
    cell(row, flow.packet_count);
    cell(row, flow.anomaly_score);
    const status = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = flow.is_anomaly ? "row-badge flagged" : "row-badge normal";
    badge.textContent = flow.is_anomaly ? "Review" : "Typical";
    status.appendChild(badge);
    row.appendChild(status);
    body.appendChild(row);
  }
  $("empty-state").hidden = true;
  $("table-wrap").hidden = false;
  resultsCsv = result.csv;
}

$("score-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!modelId) return;
  const data = new FormData(event.currentTarget);
  data.append("model_id", modelId);
  clearResults();
  setBusy(true);
  message("Analyzing flows…");
  try {
    const result = await postFile("/api/score", data);
    renderResults(result);
    $("scoring-status").textContent = "COMPLETE";
    const noun = result.flagged === 1 ? "flow" : "flows";
    message(`Analysis complete. ${result.flagged.toLocaleString()} ${noun} flagged for review.`);
  } catch (error) {
    if (error.status === 409) {
      modelId = null;
      $("training-status").textContent = "NOT TRAINED";
      $("training-status").classList.remove("ready");
      $("scoring-status").textContent = "WAITING";
    } else {
      $("scoring-status").textContent = "READY";
    }
    message(error.message || "Unable to analyze flows.", true);
  } finally {
    setBusy(false);
  }
});

$("download").addEventListener("click", () => {
  if (resultsCsv === null) return;
  const url = URL.createObjectURL(new Blob([resultsCsv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "edgeguard-results.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

controls();
