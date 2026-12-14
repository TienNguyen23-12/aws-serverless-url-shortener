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
      $("link-status").textContent = `Trạng thái: ACTIVE · Hết hạn sau ${formatDuration(remaining)}`;
    } else {
      $("link-status").textContent = "Trạng thái: đã hết hạn (mở link sẽ nhận 410 Gone).";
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
  button.disabled = true;
  const result = await apiRequest("/links", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ long_url: longUrl, ttl_seconds: readTtlSeconds() }),
  });
  button.disabled = false;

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

$("ttl-preset").addEventListener("change", () => {
  $("ttl-custom").hidden = $("ttl-preset").value !== "custom";
});
$("create-form").addEventListener("submit", handleCreate);
$("copy-btn").addEventListener("click", copyShortUrl);
$("view-stats-btn").addEventListener("click", () => {
  $("stats-short-id").value = $("view-stats-btn").dataset.shortId;
  $("stats-form").requestSubmit();
  $("stats-form").scrollIntoView({ behavior: "smooth" });
});

// ---------- Card 2: GET /{short_id}/stats (Tường, T2.6) ----------
// Helpers to reuse: apiRequest(path), describeFailure(result), showNotice(element, kind, message).

$("stats-form").addEventListener("submit", (event) => {
  event.preventDefault();
  showNotice($("stats-result"), "neutral", "Phần tra cứu thống kê đang được hoàn thiện.");
});
