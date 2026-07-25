// Point this at your backend if it's hosted somewhere other than
// the same origin the frontend is served from.
const API_BASE_URL = window.API_BASE_URL || "";

const form = document.getElementById("scholarship-form");
const submitBtn = document.getElementById("submit-btn");

const emptyState = document.getElementById("results-empty");
const loadingState = document.getElementById("results-loading");
const errorState = document.getElementById("results-error");
const outputState = document.getElementById("results-output");

function showOnly(el) {
  [emptyState, loadingState, errorState, outputState].forEach((node) => {
    node.classList.toggle("hidden", node !== el);
  });
}

// Parses the LLM's structured "1. Scholarship Name: ... Provider: ..."
// text into individual card objects. Falls back to plain text if the
// response doesn't follow the expected format.
function parseRecommendation(text) {
  const blocks = text
    .split(/\n(?=\d+\.\s*\n?Scholarship Name:)/i)
    .map((b) => b.trim())
    .filter(Boolean);

  const fields = [
    "Scholarship Name",
    "Provider",
    "Amount",
    "Deadline",
    "Application Link",
    "Eligibility Reason",
    "Required Documents",
  ];

  const cards = [];
  for (const block of blocks) {
    const data = {};
    for (let i = 0; i < fields.length; i++) {
      const field = fields[i];
      const nextField = fields[i + 1];
      const pattern = nextField
        ? new RegExp(field + ":\\s*([\\s\\S]*?)\\s*" + nextField + ":", "i")
        : new RegExp(field + ":\\s*([\\s\\S]*)", "i");
      const match = block.match(pattern);
      if (match) data[field] = match[1].trim();
    }
    if (data["Scholarship Name"]) cards.push(data);
  }

  return cards;
}

function renderResults(recommendationText) {
  const cards = parseRecommendation(recommendationText);

  outputState.innerHTML = "";

  if (cards.length === 0) {
    const p = document.createElement("div");
    p.className = "plain-response";
    p.textContent = recommendationText;
    outputState.appendChild(p);
    showOnly(outputState);
    return;
  }

  cards.forEach((card, idx) => {
    const el = document.createElement("article");
    el.className = "scholarship-card";

    const link = card["Application Link"] || "";
    const isUrl = /^https?:\/\//i.test(link);

    el.innerHTML = `
      <span class="card-index">MATCH ${String(idx + 1).padStart(2, "0")}</span>
      <h3>${escapeHtml(card["Scholarship Name"] || "Untitled scholarship")}</h3>
      <dl>
        ${card["Provider"] ? `<dt>Provider</dt><dd>${escapeHtml(card["Provider"])}</dd>` : ""}
        ${card["Amount"] ? `<dt>Amount</dt><dd>${escapeHtml(card["Amount"])}</dd>` : ""}
        ${card["Deadline"] ? `<dt>Deadline</dt><dd>${escapeHtml(card["Deadline"])}</dd>` : ""}
        ${link ? `<dt>Apply</dt><dd>${isUrl ? `<a href="${escapeAttr(link)}" target="_blank" rel="noopener">${escapeHtml(link)}</a>` : escapeHtml(link)}</dd>` : ""}
        ${card["Eligibility Reason"] ? `<dt>Why you qualify</dt><dd>${escapeHtml(card["Eligibility Reason"])}</dd>` : ""}
        ${card["Required Documents"] ? `<dt>Documents</dt><dd>${escapeHtml(card["Required Documents"])}</dd>` : ""}
      </dl>
    `;
    outputState.appendChild(el);
  });

  showOnly(outputState);
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function escapeAttr(str) {
  return str.replace(/"/g, "&quot;");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const formData = new FormData(form);
  const payload = {
    name: formData.get("name"),
    course: formData.get("course"),
    percentage: parseFloat(formData.get("percentage")),
    income: parseInt(formData.get("income"), 10),
    state: formData.get("state"),
    category: formData.get("category"),
    gender: formData.get("gender"),
    year: formData.get("year"),
  };

  submitBtn.disabled = true;
  showOnly(loadingState);

  try {
    const response = await fetch(`${API_BASE_URL}/api/recommend`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errBody = await response.json().catch(() => ({}));
      throw new Error(errBody.detail || `Request failed (${response.status})`);
    }

    const data = await response.json();
    renderResults(data.recommendation || "No recommendation returned.");
  } catch (err) {
    errorState.textContent = `Something went wrong: ${err.message}`;
    showOnly(errorState);
  } finally {
    submitBtn.disabled = false;
  }
});
