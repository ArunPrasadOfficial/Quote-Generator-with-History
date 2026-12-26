"use strict";
const $ = (selector) => document.querySelector(selector);

// Fetch JSON with a timeout; throws an Error carrying a readable message.
async function api(url, method = "GET", body) {
  const options = { method, signal: AbortSignal.timeout(10000) };
  if (body !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Cannot reach the server. Check that it is running and try again.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new Error((data && data.error) || "The request failed. Please try again.");
  }
  return data;
}

// Create an element; text is always set with textContent, never as HTML.
function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

const showError = (message = "") => { $("#error").textContent = message; };

function render({ latest, history }) {
  if (latest) {
    $("#quote").textContent = `“${latest.text}”`;
    $("#author").textContent = latest.author;
  }
  $("#history").replaceChildren(...history.map((quote) => {
    const item = el("li");
    item.append(el("div", "", quote.text), el("small", "muted",
      `${quote.author}, ${new Date(quote.fetched_at).toLocaleString()}`));
    return item;
  }));
}

$("#fetch").addEventListener("click", async () => {
  showError();
  $("#status").textContent = "Fetching…";
  $("#fetch").disabled = true;
  try {
    const data = await api("/quotes/fetch", "POST");
    render(data);
    $("#status").textContent = data.duplicate ? "Already in your history, so not saved again." : "Saved.";
  } catch (error) {
    $("#status").textContent = "";
    showError(error.message);
  } finally {
    $("#fetch").disabled = false;
  }
});

api("/quotes").then(render).catch((error) => showError(error.message));
