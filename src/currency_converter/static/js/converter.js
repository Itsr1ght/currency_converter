const form = document.querySelector("#converter-form");
const fromSelect = document.querySelector("#from_currency");
const toSelect = document.querySelector("#to_currency");
const submitButton = document.querySelector("#convert-button");
const result = document.querySelector("#conversion-result");
const error = document.querySelector("#form-error");
document.querySelector("#current-year").textContent = new Date().getFullYear();

function showError(message) {
  error.textContent = message;
  error.hidden = !message;
}

function formatAmount(value, currency) {
  return new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: 2 }).format(value);
}

let historyDays = 30;
let historyRequestId = 0;
const historyStatus = document.querySelector("#history-status");
const historySvg = document.querySelector("#rate-chart");
const historySummary = document.querySelector("#history-summary");
const svgNamespace = "http://www.w3.org/2000/svg";

function svgElement(name, attributes = {}, text = "") {
  const element = document.createElementNS(svgNamespace, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text) element.textContent = text;
  return element;
}

function formatRate(value) {
  return Number(value).toLocaleString(undefined, { maximumSignificantDigits: 6 });
}

function renderHistory(data) {
  const points = data.points;
  const width = 720;
  const height = 280;
  const margin = { top: 16, right: 18, bottom: 36, left: 68 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const values = points.map((point) => Number(point.rate));
  let min = Math.min(...values);
  let max = Math.max(...values);
  const padding = max === min ? Math.abs(max) * 0.02 || 0.01 : (max - min) * 0.12;
  min -= padding;
  max += padding;
  const x = (index) => margin.left + (index / Math.max(points.length - 1, 1)) * plotWidth;
  const y = (value) => margin.top + ((max - value) / (max - min)) * plotHeight;

  historySvg.replaceChildren(
    svgElement("title", { id: "chart-title" }, `${data.from} to ${data.to} exchange rate history`),
    svgElement("desc", { id: "chart-description" }, `Daily reference rates over the last ${data.days} days.`),
  );

  for (let index = 0; index < 5; index += 1) {
    const value = max - ((max - min) * index) / 4;
    const yPosition = margin.top + (plotHeight * index) / 4;
    historySvg.append(
      svgElement("line", { x1: margin.left, y1: yPosition, x2: width - margin.right, y2: yPosition, class: "chart-grid" }),
      svgElement("text", { x: margin.left - 10, y: yPosition + 4, "text-anchor": "end", class: "chart-axis-label" }, formatRate(value)),
    );
  }

  const path = points.map((point, index) => `${index === 0 ? "M" : "L"}${x(index)},${y(Number(point.rate))}`).join(" ");
  historySvg.append(svgElement("path", { d: path, class: "chart-line" }));
  historySvg.append(svgElement("circle", { cx: x(points.length - 1), cy: y(values.at(-1)), r: 5, class: "chart-endpoint" }));

  const dateFormat = new Intl.DateTimeFormat(undefined, historyDays > 90
    ? { month: "short", year: "2-digit" }
    : { month: "short", day: "numeric" });
  historySvg.append(
    svgElement("text", { x: margin.left, y: height - 8, class: "chart-axis-label" }, dateFormat.format(new Date(`${points[0].date}T00:00:00`))),
    svgElement("text", { x: width - margin.right, y: height - 8, "text-anchor": "end", class: "chart-axis-label" }, dateFormat.format(new Date(`${points.at(-1).date}T00:00:00`))),
  );

  const first = values[0];
  const last = values.at(-1);
  const change = ((last - first) / first) * 100;
  historySummary.textContent = `1 ${data.from} moved from ${formatRate(first)} to ${formatRate(last)} ${data.to} (${change >= 0 ? "+" : ""}${change.toFixed(2)}%) over this period.`;
  historyStatus.textContent = `${points.length} daily observations · ${data.from} → ${data.to} · Latest rate: ${points.at(-1).date}`;
  historySvg.removeAttribute("hidden");
}

async function loadHistory() {
  if (!fromSelect.value || !toSelect.value) return;
  const requestId = ++historyRequestId;
  historyStatus.textContent = "Loading rate history…";
  historySummary.textContent = "";
  historySvg.setAttribute("hidden", "");
  const params = new URLSearchParams({ from_currency: fromSelect.value, to_currency: toSelect.value, days: historyDays });
  try {
    const response = await fetch(`/api/history?${params}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail ?? "Unable to load rate history.");
    if (requestId !== historyRequestId) return;
    if (data.points.length < 2) {
      historyStatus.textContent = "There is not enough historical data to draw this chart.";
      return;
    }
    renderHistory(data);
  } catch (e) {
    if (requestId !== historyRequestId) return;
    historyStatus.textContent = e.message || "Unable to load rate history.";
  }
}

async function loadCurrencies() {
  try {
    const response = await fetch("/api/currencies");
    if (!response.ok) throw new Error("Could not load currencies.");
    const data = await response.json();
    for (const select of [fromSelect, toSelect]) {
      const initial = select.dataset.initial;
      select.replaceChildren(...data.currencies.map(({ code, name }) => {
        const option = document.createElement("option");
        option.value = code;
        option.textContent = `${code} — ${name}`;
        return option;
      }));
      select.value = data.currencies.some(({ code }) => code === initial) ? initial : data.currencies[0]?.code;
    }
    loadHistory();
  } catch (e) {
    for (const select of [fromSelect, toSelect]) {
      select.replaceChildren(new Option("Unable to load currencies", ""));
      select.disabled = true;
    }
    showError(e.message);
  }
}

document.querySelector("#swap-button").addEventListener("click", () => {
  const from = fromSelect.value;
  fromSelect.value = toSelect.value;
  toSelect.value = from;
  loadHistory();
});

fromSelect.addEventListener("change", loadHistory);
toSelect.addEventListener("change", loadHistory);
document.querySelectorAll("[data-days]").forEach((button) => {
  button.addEventListener("click", () => {
    historyDays = Number(button.dataset.days);
    document.querySelectorAll("[data-days]").forEach((periodButton) => {
      const selected = periodButton === button;
      periodButton.setAttribute("aria-pressed", String(selected));
      periodButton.classList.toggle("is-link", selected);
    });
    loadHistory();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  result.hidden = true;
  submitButton.classList.add("is-loading");
  submitButton.disabled = true;
  const params = new URLSearchParams({ from_currency: fromSelect.value, to_currency: toSelect.value, amount: document.querySelector("#amount").value });
  try {
    const response = await fetch(`/api/convert?${params}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail ?? "Conversion failed. Please check your entries.");
    document.querySelector("#rate-summary").textContent = `1 ${data.from} = ${Number(data.rate).toLocaleString(undefined, { maximumSignificantDigits: 8 })} ${data.to} · Rate date: ${data.date}`;
    document.querySelector("#result-amount").textContent = formatAmount(Number(data.result), data.to);
    document.querySelector("#result-detail").textContent = `${formatAmount(Number(data.amount), data.from)} converted to ${data.to}`;
    result.hidden = false;
  } catch (e) {
    showError(e.message || "Unable to convert right now.");
  } finally {
    submitButton.classList.remove("is-loading");
    submitButton.disabled = false;
  }
});

loadCurrencies();
