"use strict";

// Renders a model-agnostic training report as an animated staged flow.
// Any model family (forest, autoencoder, transformer, ...) only has to supply
// the report fields: stages, raw/tensor samples, an optional fitting trace and
// score histogram.
const TrainingFlow = (() => {
  const $ = (id) => document.getElementById(id);
  const SVG = "http://www.w3.org/2000/svg";
  const PANELS = ["panel-data", "panel-tensor", "panel-fit", "panel-scores", "panel-validation"];
  let run = 0;
  let current = null;
  let stepIndex = 0;
  let playing = false;

  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const fmt = (value) => Number(value).toLocaleString(undefined, { maximumSignificantDigits: 4 });

  function svg(name, attrs, text) {
    const node = document.createElementNS(SVG, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function table(target, header, rows, heat) {
    target.replaceChildren();
    const cols = { "--cols": header.length };
    [header, ...rows].forEach((cells, index) => {
      const row = document.createElement("div");
      row.className = "mini-row";
      Object.entries(cols).forEach(([key, value]) => row.style.setProperty(key, value));
      cells.forEach((cell, column) => {
        const item = document.createElement("div");
        item.className = index === 0 ? "mini-cell head" : "mini-cell";
        item.textContent = index === 0 ? cell : heat ? Number(cell).toFixed(2) : fmt(cell);
        if (index > 0) {
          item.style.animationDelay = `${(index * header.length + column) * 35}ms`;
          if (heat) item.style.background = `rgba(12, 109, 94, ${0.08 + 0.5 * cell})`;
        }
        row.append(item);
      });
      target.append(row);
    });
  }

  function clearCharts() {
    ["fit-chart", "score-chart"].forEach((id) => $(id).replaceChildren());
    ["data-table", "tensor-table"].forEach((id) => $(id).replaceChildren());
    ["data-shape", "tensor-shape", "fit-counter", "score-counter"].forEach((id) => { $(id).textContent = ""; });
    $("split-summary").textContent = "";
    $("validation-summary").textContent = "";
    $("fit-caption").textContent = "";
  }

  function setStages(stages, activeIndex) {
    const list = $("flow-stages");
    if (list.children.length !== stages.length) {
      list.replaceChildren();
      stages.forEach((stage) => {
        const item = document.createElement("li");
        item.className = "flow-stage";
        const title = document.createElement("strong");
        title.textContent = stage.title;
        const detail = document.createElement("span");
        detail.textContent = stage.detail;
        item.append(title, detail);
        if (Number.isFinite(stage.ms) && stage.ms > 0) {
          const time = document.createElement("em");
          time.textContent = `${stage.ms.toLocaleString()} ms measured`;
          item.append(time);
        }
        list.append(item);
      });
    }
    [...list.children].forEach((item, index) => {
      item.classList.toggle("complete", index < activeIndex);
      item.classList.toggle("active", index === activeIndex);
    });
  }

  function showPanels(count) {
    PANELS.forEach((id, index) => {
      $(id).hidden = index >= count;
      $(id).classList.toggle("visible", index < count);
    });
  }

  function drawAxes(chart, xLabel, yLabel) {
    chart.append(
      svg("line", { x1: 30, y1: 105, x2: 310, y2: 105, class: "axis" }),
      svg("line", { x1: 30, y1: 10, x2: 30, y2: 105, class: "axis" }),
      svg("text", { x: 170, y: 125, "text-anchor": "middle" }, xLabel),
      svg("text", { x: 4, y: 12 }, yLabel),
    );
  }

  async function drawTrace(trace, token, animate) {
    const chart = $("fit-chart");
    chart.replaceChildren();
    if (!trace) {
      $("fit-caption").textContent = "This model did not provide a fitting trace.";
      return;
    }
    drawAxes(chart, `${trace.step_unit} built`, "high");
    chart.append(svg("text", { x: 4, y: 108 }, "low"));
    const top = Math.max(...trace.points.map((point) => point.value)) || 1;
    const position = (point) => [
      30 + (point.step / trace.total_steps) * 280,
      105 - (point.value / top) * 90,
    ];
    const line = svg("polyline", { class: "line", points: "" });
    chart.append(line);
    $("fit-caption").textContent = `${trace.metric}. ${trace.description}`;
    const coordinates = [];
    for (const point of trace.points) {
      if (token !== run) return;
      coordinates.push(position(point).join(","));
      line.setAttribute("points", coordinates.join(" "));
      $("fit-counter").textContent = `${point.step} / ${trace.total_steps} ${trace.step_unit} · ${trace.metric.toLowerCase()} ${fmt(point.value)}`;
      if (animate && !reduced()) await sleep(110);
    }
  }

  async function drawScores(scores, token, animate) {
    const chart = $("score-chart");
    chart.replaceChildren();
    drawAxes(chart, "anomaly score (higher = more unusual)", "flows");
    const peak = Math.max(...scores.counts) || 1;
    const low = Math.min(scores.edges[0], scores.threshold);
    const span = Math.max(scores.edges[scores.edges.length - 1], scores.threshold) - low || 1;
    const x = (value) => 30 + Math.min(1, Math.max(0, (value - low) / span)) * 280;
    scores.counts.forEach((count, index) => {
      const left = x(scores.edges[index]);
      const right = x(scores.edges[index + 1]);
      const height = (count / peak) * 90;
      const bar = svg("rect", {
        x: left + 0.5, y: 105 - height, width: Math.max(1, right - left - 1), height,
        class: scores.edges[index] >= scores.threshold ? "bar over" : "bar",
      });
      bar.style.animationDelay = `${index * 25}ms`;
      chart.append(bar);
    });
    if (animate && !reduced()) await sleep(scores.counts.length * 25 + 500);
    if (token !== run) return;
    const mark = x(scores.threshold);
    chart.append(
      svg("line", { x1: mark, y1: 8, x2: mark, y2: 105, class: "threshold" }),
      svg("text", { x: Math.min(mark + 3, 270), y: 16 }, "threshold"),
    );
    $("score-counter").textContent = `threshold ${fmt(scores.threshold)}`;
  }

  function stopPlayback() {
    run += 1;
    playing = false;
    $("replay-training").textContent = "Play walkthrough ▶";
  }

  async function showStep(index, token) {
    const report = current;
    const stage = report.stages[index];
    stepIndex = index;
    clearCharts();
    setStages(report.stages, index);
    showPanels([1, 2, 3, 3, 4, 5, 5][index]);
    $("flow-note").textContent = `Step ${index + 1} of ${report.stages.length}: ${stage.title}. Training has already finished; this is a guided replay.`;
    $("lesson-title").textContent = stage.title;
    $("lesson-what").textContent = stage.lesson.what;
    $("lesson-why").textContent = stage.lesson.why;
    $("lesson-observe").textContent = stage.lesson.observe;
    $("lesson-previous").disabled = index === 0;
    $("lesson-next").disabled = index === report.stages.length - 1;
    $("data-shape").textContent = `${(report.split.training + report.split.validation).toLocaleString()} rows`;
    $("split-summary").textContent = `Random 80/20 split (seed 42): ${report.split.training.toLocaleString()} training / ${report.split.validation.toLocaleString()} validation.`;
    table($("data-table"), report.columns, report.raw_sample, false);
    if (index >= 1) {
      $("tensor-shape").textContent = `shape ${report.tensor_shape.join(" × ")}`;
      table($("tensor-table"), report.columns, report.tensor_sample, true);
    }
    if (index === 2) {
      drawAxes($("fit-chart"), "", "high");
      $("fit-counter").textContent = "no model state yet";
    } else if (index >= 3) {
      await drawTrace(report.trace, token, index === 3);
    }
    if (token !== run) return;
    if (index >= 4) await drawScores(report.scores, token, index === 4);
    if (token !== run) return;
    if (index >= 5) {
      $("validation-summary").textContent = `${report.validation.flagged.toLocaleString()} of ${report.validation.total.toLocaleString()} held-out flows flagged (${(report.validation.flag_rate * 100).toFixed(1)}%).`;
    }
  }

  function navigate(index) {
    stopPlayback();
    showStep(index, run);
  }

  async function play() {
    if (playing) {
      stopPlayback();
      showStep(stepIndex, run);
      return;
    }
    const token = ++run;
    playing = true;
    $("replay-training").textContent = "Pause walkthrough ❚❚";
    for (let index = 0; index < current.stages.length; index += 1) {
      await showStep(index, token);
      if (token !== run) return;
      if (index < current.stages.length - 1) await sleep(4000);
      if (token !== run) return;
    }
    stopPlayback();
  }

  $("lesson-previous").addEventListener("click", () => navigate(stepIndex - 1));
  $("lesson-next").addEventListener("click", () => navigate(stepIndex + 1));

  return {
    begin() {
      stopPlayback();
      current = null;
      clearCharts();
      $("flow-stages").replaceChildren();
      showPanels(0);
      $("flow-lesson").hidden = true;
      $("training-flow").hidden = false;
      $("replay-training").disabled = true;
      $("flow-note").textContent = "Training in progress. The stage-by-stage flow appears when it finishes.";
      $("flow-disclaimer").textContent = "";
    },
    show(report) {
      stopPlayback();
      current = report;
      $("flow-stages").replaceChildren();
      $("flow-lesson").hidden = false;
      $("replay-training").disabled = false;
      $("flow-disclaimer").textContent = `${report.family}: this is a replay, not live training. A flagged rate is not accuracy; meaningful evaluation needs labeled, independently held-out data.`;
      return showStep(0, run);
    },
    replay() {
      if (current) play();
    },
    reset() {
      stopPlayback();
      current = null;
      $("flow-lesson").hidden = true;
      $("training-flow").hidden = true;
      $("replay-training").disabled = true;
    },
  };
})();
