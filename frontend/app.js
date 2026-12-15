"use strict";

const API_BASE_URL = (window.API_BASE_URL || "").replace(/\/+$/, "");

const $ = (id) => document.getElementById(id);

/** Show a message box. kind: success | error | expired | warning | neutral */
function showNotice(element, kind, message) {
  element.className = `notice ${kind}`;
  element.textContent = message;
  element.hidden = false;
}

/**
 * Call the API. Always resolves to {status, data}; status 0 means the request never got a response
 * (network failure or a response without CORS headers).
 */
async function apiRequest(path, options) {
  if (!API_BASE_URL) {
    return { status: 0, data: { message: "Chưa cấu hình API_BASE_URL (chạy scripts/deploy_frontend.ps1)." } };
  }
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, options);
    const data = await response.json().catch(() => ({}));
    return { status: response.status, data };
  } catch {
    return { status: 0, data: {} };
  }
}

/** Message for failures that are not specific to one form. */
function describeFailure({ status, data }) {
  if (status === 429 || status >= 500) {
    return "Hệ thống đang quá tải hoặc gặp lỗi, hãy thử lại sau vài giây.";
  }
  return data.message || "Không kết nối được tới hệ thống, hãy thử lại sau.";
}

// ---------- Card 1: POST /links ----------

let countdownTimer = null;

function readTtlSeconds() {
  const preset = $("ttl-preset").value;
  return Number(preset === "custom" ? $("ttl-custom").value : preset);
}

function formatDuration(totalSeconds) {
  const days = Math.floor(totalSeconds / 86400);
  const clock = [totalSeconds % 86400 / 3600, totalSeconds % 3600 / 60, totalSeconds % 60]
    .map((part) => String(Math.floor(part)).padStart(2, "0"))
    .join(":");
  return days > 0 ? `${days} ngày ${clock}` : clock;
}

function startCountdown(ttlExpire) {
  clearInterval(countdownTimer);
  const render = () => {
    const remaining = ttlExpire - Math.floor(Date.now() / 1000);
    if (remaining > 0) {
      $("link-status").textContent = `Hết hạn sau ${formatDuration(remaining)}`;
    } else {
      $("link-status").textContent = "Đã hết hạn (mở link sẽ nhận 410 Gone)";
      clearInterval(countdownTimer);
    }
  };
  countdownTimer = setInterval(render, 1000);
  render();
}

function showCreatedLink(link) {
  const shortUrl = $("short-url");
  shortUrl.textContent = link.short_url;
  shortUrl.href = link.short_url;
  $("open-link").href = link.short_url;
  $("view-stats-btn").dataset.shortId = link.short_id;
  $("copy-btn").textContent = "Sao chép";
  $("create-result").hidden = false;
  startCountdown(link.ttl_expire);
}

function syncTtlUi(value) {
  $("ttl-preset").value = value;
  const isCustom = value === "custom";
  $("ttl-custom").hidden = !isCustom;
  const customWrap = $("ttl-custom-wrap");
  if (customWrap) {
    customWrap.hidden = !isCustom;
  }
  document.querySelectorAll(".ttl-chip").forEach((chip) => {
    chip.classList.toggle("is-active", chip.dataset.ttl === value);
  });
  if (isCustom) {
    $("ttl-custom").focus();
  }
}

async function handleCreate(event) {
  event.preventDefault();
  const errorBox = $("create-error");
  errorBox.hidden = true;
  $("create-result").hidden = true;
  clearInterval(countdownTimer);

  const longUrl = $("long-url").value.trim();
  if (!longUrl) {
    showNotice(errorBox, "error", "Hãy nhập URL cần rút gọn.");
    return;
  }

  const button = $("create-submit");
  const labelSpan = button.querySelector("span");
  const originalText = labelSpan ? labelSpan.textContent : button.textContent;
  button.disabled = true;
  if (labelSpan) {
    labelSpan.textContent = "Đang tạo liên kết...";
  }

  const result = await apiRequest("/links", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ long_url: longUrl, ttl_seconds: readTtlSeconds() }),
  });

  button.disabled = false;
  if (labelSpan) {
    labelSpan.textContent = originalText;
  }

  if (result.status === 201) {
    showCreatedLink(result.data);
  } else if (result.status === 400) {
    showNotice(errorBox, "error", `400 ${result.data.error}: ${result.data.message}`);
  } else {
    showNotice(errorBox, result.status === 0 ? "neutral" : "warning", describeFailure(result));
  }
}

// The S3 website endpoint is plain HTTP, where navigator.clipboard does not exist.
async function copyShortUrl() {
  const text = $("short-url").textContent;
  let copied = false;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch {
    const helper = document.createElement("textarea");
    helper.value = text;
    document.body.appendChild(helper);
    helper.select();
    copied = document.execCommand("copy");
    helper.remove();
  }
  $("copy-btn").textContent = copied ? "Đã sao chép" : "Không sao chép được";
}

document.querySelectorAll(".ttl-chip").forEach((chip) => {
  chip.addEventListener("click", () => syncTtlUi(chip.dataset.ttl));
});
$("ttl-preset").addEventListener("change", () => syncTtlUi($("ttl-preset").value));
$("create-form").addEventListener("submit", handleCreate);
$("copy-btn").addEventListener("click", copyShortUrl);
$("view-stats-btn").addEventListener("click", () => {
  $("stats-short-id").value = $("view-stats-btn").dataset.shortId;
  $("stats-form").requestSubmit();
  if (window.innerWidth <= 880) {
    $("stats-form").scrollIntoView({ behavior: "smooth" });
  }
});

// ---------- Card 2: GET /{short_id}/stats (Tường, T2.6) ----------
// textContent only: long_url is user input and must never be parsed as HTML.

const SHORT_ID_PATTERN = /^[A-Za-z0-9_-]{4,16}$/;

let statsTimer = null;
let statsRequest = 0;

/** Accept a bare short_id or a pasted link (with or without a trailing /stats). */
function readShortId(value) {
  const parts = value.trim().split(/[?#]/)[0].split("/").filter(Boolean);
  if (parts.length > 1 && parts[parts.length - 1] === "stats") {
    parts.pop();
  }
  return parts.pop() || "";
}

function formatTime(isoText) {
  return isoText ? new Date(isoText).toLocaleString("vi-VN") : "không rõ";
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

function createMetricBox(label, value, isSmall) {
  const box = el("div", "metric-box");
  box.appendChild(el("span", "metric-label", label));
  const valNode = el("span", isSmall ? "metric-value is-sm" : "metric-value", value);
  box.appendChild(valNode);
  return { box, valNode };
}

function createDetailRow(label, value, isMono) {
  const row = el("div", "detail-row");
  row.appendChild(el("span", "detail-label", label));
  row.appendChild(el("span", isMono ? "detail-value is-mono" : "detail-value", value));
  return row;
}

function createStatusBadge(kind, label) {
  const badge = el("span", `status-badge status-${kind}`);
  badge.appendChild(el("span", "status-dot"));
  badge.appendChild(el("span", "", label));
  return badge;
}

function showActiveStats(box, shortId, data) {
  box.className = "notice success";
  box.textContent = "";

  const header = el("div", "stats-header");
  header.appendChild(createStatusBadge("active", "ACTIVE · 200 OK"));
  header.appendChild(el("span", "stats-id-chip", data.short_id || shortId));
  box.appendChild(header);

  const metrics = el("div", "stats-metrics");
  metrics.appendChild(createMetricBox("Lượt click", String(data.clicks ?? 0), false).box);

  let countdownValNode = null;
  if (data.ttl_expire === null || data.ttl_expire === undefined) {
    metrics.appendChild(createMetricBox("Thời hạn TTL", "Không giới hạn", true).box);
  } else {
    const ttlMetric = createMetricBox("Hết hạn sau", "—", true);
    countdownValNode = ttlMetric.valNode;
    metrics.appendChild(ttlMetric.box);
  }
  box.appendChild(metrics);

  const details = el("div", "stats-details");
  details.appendChild(createDetailRow("URL gốc", data.long_url || "", true));
  details.appendChild(createDetailRow("Tạo lúc", formatTime(data.created_at), false));
  box.appendChild(details);

  box.hidden = false;

  if (countdownValNode) {
    const render = () => {
      const remaining = data.ttl_expire - Math.floor(Date.now() / 1000);
      if (remaining > 0) {
        countdownValNode.textContent = formatDuration(remaining);
      } else {
        countdownValNode.textContent = "Vừa hết hạn — tra cứu lại";
        clearInterval(statsTimer);
      }
    };
    statsTimer = setInterval(render, 1000);
    render();
  }
}

function showExpiredStats(box, shortId, data) {
  box.className = "notice expired";
  box.textContent = "";

  const header = el("div", "stats-header");
  header.appendChild(createStatusBadge("expired", "HTTP 410 GONE"));
  header.appendChild(el("span", "stats-id-chip", data.short_id || shortId));
  box.appendChild(header);

  box.appendChild(
    el("p", "expired-summary", "Liên kết này đã hết hạn TTL và bị vô hiệu hóa.")
  );

  const metrics = el("div", "stats-metrics");
  metrics.appendChild(createMetricBox("Lượt click trước đó", String(data.clicks ?? 0), false).box);
  metrics.appendChild(createMetricBox("Hết hạn lúc", formatTime(data.expired_at), true).box);
  box.appendChild(metrics);

  box.hidden = false;
}

async function handleStats(event) {
  event.preventDefault();
  const box = $("stats-result");
  const emptyState = $("stats-empty");
  const requestNumber = ++statsRequest;
  clearInterval(statsTimer);

  const shortId = readShortId($("stats-short-id").value);
  if (!SHORT_ID_PATTERN.test(shortId)) {
    if (emptyState) {
      emptyState.hidden = true;
    }
    showNotice(box, "error", "Mã short_id phải gồm 4–16 ký tự chữ, số, dấu - hoặc _.");
    return;
  }

  if (emptyState) {
    emptyState.hidden = true;
  }
  showNotice(box, "neutral", "Đang tra cứu dữ liệu...");

  const result = await apiRequest(`/${shortId}/stats`);
  // A newer lookup was started while this one was in flight.
  if (requestNumber !== statsRequest) {
    return;
  }

  if (result.status === 200) {
    showActiveStats(box, shortId, result.data);
  } else if (result.status === 410) {
    showExpiredStats(box, shortId, result.data);
  } else if (result.status === 404) {
    showNotice(box, "neutral", "404 Not Found: không tìm thấy liên kết rút gọn này.");
  } else if (result.status === 400) {
    showNotice(box, "error", `400 ${result.data.error}: ${result.data.message}`);
  } else {
    showNotice(box, result.status === 0 ? "neutral" : "warning", describeFailure(result));
  }
}

$("stats-form").addEventListener("submit", handleStats);
