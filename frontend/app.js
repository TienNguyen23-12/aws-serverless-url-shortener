"use strict";

const API_BASE_URL = (window.API_BASE_URL || "").replace(/\/+$/, "");

const $ = (id) => document.getElementById(id);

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

/** Show a message card. kind: error | neutral */
function showNotice(element, kind, message) {
  element.className = `notice ${kind}`;
  const icon = el("span", "icon", "info");
  icon.setAttribute("aria-hidden", "true");
  element.replaceChildren(icon, el("span", "", message));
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

/** Show failures that are not specific to one form. */
function showFailure(element, { status, data }) {
  if (status === 429 || status >= 500) {
    showNotice(element, "error", `Hệ thống đang bận, hãy thử lại sau vài giây (lỗi ${status}).`);
    return;
  }
  showNotice(element, "error", data.message || "Không kết nối được tới hệ thống, hãy thử lại sau.");
}

function formatDuration(totalSeconds) {
  const days = Math.floor(totalSeconds / 86400);
  const clock = [totalSeconds % 86400 / 3600, totalSeconds % 3600 / 60, totalSeconds % 60]
    .map((part) => String(Math.floor(part)).padStart(2, "0"))
    .join(":");
  return days > 0 ? `${days} ngày ${clock}` : clock;
}

/** Clock time for today, date and time otherwise. */
function formatTime(value) {
  if (!value) {
    return "không rõ";
  }
  const date = new Date(value);
  return date.toDateString() === new Date().toDateString()
    ? date.toLocaleTimeString("vi-VN")
    : date.toLocaleString("vi-VN");
}

/**
 * Count down to the moment a link becomes 410 Gone: writes the text and drains the bar.
 * ttlExpire is epoch seconds; without a known totalSeconds the bar is hidden.
 * Returns the interval id so the caller can cancel it.
 */
function startCountdown(text, bar, ttlExpire, totalSeconds, onExpire) {
  bar.hidden = !(totalSeconds > 0);
  let timer = null;
  const render = () => {
    const remaining = ttlExpire - Math.floor(Date.now() / 1000);
    if (remaining > 0) {
      text.textContent = `Hết hạn sau ${formatDuration(remaining)}`;
      if (totalSeconds > 0) {
        bar.firstElementChild.style.transform = `scaleX(${Math.min(1, remaining / totalSeconds)})`;
      }
      return;
    }
    clearInterval(timer);
    text.textContent = "Đã hết hạn, mở link sẽ báo lỗi 410 Gone";
    onExpire();
  };
  timer = setInterval(render, 1000);
  render();
  return timer;
}

// ---------- Create: POST /links ----------

const MIN_CUSTOM_TTL = 60;
const MAX_TTL = 2592000; // 30 days, the API limit

let countdownTimer = null;
let copyResetTimer = null;

function selectedTtl() {
  return document.querySelector('input[name="ttl"]:checked').value;
}

function readTtlSeconds() {
  const preset = selectedTtl();
  if (preset !== "custom") {
    return Number(preset);
  }
  return Number($("ttl-custom-value").value) * Number($("ttl-custom-unit").value);
}

function showCreatedLink(link) {
  const card = $("create-result");
  const shortUrl = $("short-url");
  shortUrl.textContent = link.short_url;
  shortUrl.href = link.short_url;
  $("view-stats-btn").dataset.shortId = link.short_id;
  clearTimeout(copyResetTimer);
  $("copy-label").textContent = "Sao chép";
  card.classList.remove("is-expired");
  card.hidden = false;
  countdownTimer = startCountdown($("create-expiry"), $("create-bar"), link.ttl_expire, link.ttl_seconds,
    () => card.classList.add("is-expired"));
  card.scrollIntoView({ block: "nearest" });
}

async function handleCreate(event) {
  event.preventDefault();
  const errorBox = $("create-error");
  errorBox.hidden = true;
  $("create-result").hidden = true;
  clearInterval(countdownTimer);

  const longUrl = $("long-url").value.trim();
  if (!longUrl) {
    showNotice(errorBox, "error", "Hãy dán link cần rút gọn vào ô trên.");
    return;
  }

  const ttlSeconds = readTtlSeconds();
  if (selectedTtl() === "custom"
      && !(Number.isInteger(ttlSeconds) && ttlSeconds >= MIN_CUSTOM_TTL && ttlSeconds <= MAX_TTL)) {
    showNotice(errorBox, "error", "Thời hạn cần từ 1 phút đến 30 ngày.");
    return;
  }

  const button = $("create-submit");
  button.disabled = true;
  $("create-label").textContent = "Đang tạo…";

  const result = await apiRequest("/links", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ long_url: longUrl, ttl_seconds: ttlSeconds }),
  });

  button.disabled = false;
  $("create-label").textContent = "Rút gọn";

  if (result.status === 201) {
    showCreatedLink(result.data);
  } else if (result.status === 400) {
    showNotice(errorBox, "error", result.data.message);
  } else {
    showFailure(errorBox, result);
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
  $("copy-label").textContent = copied ? "Đã chép" : "Không chép được";
  clearTimeout(copyResetTimer);
  copyResetTimer = setTimeout(() => {
    $("copy-label").textContent = "Sao chép";
  }, 1500);
}

document.querySelectorAll('input[name="ttl"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    $("ttl-custom-row").hidden = selectedTtl() !== "custom";
  });
});
// The browser may restore the previous choice on reload.
$("ttl-custom-row").hidden = selectedTtl() !== "custom";
$("create-form").addEventListener("submit", handleCreate);
$("copy-btn").addEventListener("click", copyShortUrl);
$("view-stats-btn").addEventListener("click", () => {
  $("stats-short-id").value = $("view-stats-btn").dataset.shortId;
  $("stats-form").requestSubmit();
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  $("stats-section").scrollIntoView({ behavior: calm ? "auto" : "smooth" });
});

// ---------- Lookup: GET /{short_id}/stats (Tường, T2.6) ----------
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

/** Turn the stats slot into a result card headed by the code and its state. */
function openResult(box, shortId, status, clicks, expired) {
  box.className = expired ? "result result-active is-expired" : "result result-active";
  const text = el("div", "result-text");
  text.append(el("span", "mono", shortId), el("span", "status", status));
  const count = el("div", "count");
  count.append(el("strong", "", String(clicks)), "lượt click");
  const main = el("div", "result-main");
  main.append(text, count);
  box.replaceChildren(main);
  box.hidden = false;
}

function createDetails(rows) {
  const list = el("dl", "details");
  rows.forEach(([label, value]) => list.append(el("dt", "", label), el("dd", "", value)));
  return list;
}

function showActiveStats(box, shortId, data) {
  openResult(box, data.short_id || shortId, "Đang hoạt động", data.clicks ?? 0, false);

  const expiry = el("span", "expiry", "Link này không có hạn dùng.");
  const bar = el("div", "bar");
  bar.setAttribute("aria-hidden", "true");
  bar.appendChild(el("span"));
  bar.hidden = true;
  const timing = el("div", "result-text");
  timing.setAttribute("aria-live", "off");
  timing.append(expiry, bar);

  box.append(timing, createDetails([
    ["Đi đến", data.long_url || ""],
    ["Tạo lúc", formatTime(data.created_at)],
  ]));

  if (data.ttl_expire === null || data.ttl_expire === undefined) {
    return;
  }

  const total = data.ttl_expire - Math.floor(Date.parse(data.created_at) / 1000);
  statsTimer = startCountdown(expiry, bar, data.ttl_expire, total, () => {
    box.classList.add("is-expired");
    box.querySelector(".status").textContent = "Vừa hết hạn";
  });
}

function showExpiredStats(box, shortId, data) {
  openResult(box, data.short_id || shortId, "Đã hết hạn (410 Gone)", data.clicks ?? 0, true);
  box.append(createDetails([["Hết hạn lúc", formatTime(data.expired_at)]]));
}

async function handleStats(event) {
  event.preventDefault();
  const box = $("stats-result");
  const requestNumber = ++statsRequest;
  clearInterval(statsTimer);

  const shortId = readShortId($("stats-short-id").value);
  if (!SHORT_ID_PATTERN.test(shortId)) {
    showNotice(box, "error", "Mã gồm 4 đến 16 ký tự: chữ, số, dấu - hoặc _.");
    return;
  }

  showNotice(box, "neutral", "Đang tải…");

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
    showNotice(box, "error", "Không tìm thấy link này (404). Hãy kiểm tra lại mã.");
  } else if (result.status === 400) {
    showNotice(box, "error", result.data.message);
  } else {
    showFailure(box, result);
  }
}

$("stats-form").addEventListener("submit", handleStats);
