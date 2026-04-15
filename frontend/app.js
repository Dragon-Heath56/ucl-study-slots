const endpointInput = document.querySelector("#api-endpoint");
const saveEndpointButton = document.querySelector("#save-endpoint");
const form = document.querySelector("#slot-form");
const refreshButton = document.querySelector("#refresh-slots");
const statusText = document.querySelector("#status");
const slotsContainer = document.querySelector("#slots");
const template = document.querySelector("#slot-card-template");

const API_KEY = "ucl-study-slots-api";

endpointInput.value = localStorage.getItem(API_KEY) || "";

saveEndpointButton.addEventListener("click", () => {
  const endpoint = endpointInput.value.trim().replace(/\/$/, "");
  localStorage.setItem(API_KEY, endpoint);
  endpointInput.value = endpoint;
  setStatus("API endpoint saved.", "ok");
  loadSessions();
});

refreshButton.addEventListener("click", loadSessions);

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form).entries());
  data.capacity = Number(data.capacity);

  try {
    await request("/sessions", {
      method: "POST",
      body: JSON.stringify(data),
    });
    form.reset();
    form.moduleCode.value = "COMP0005";
    form.capacity.value = "4";
    setStatus("Study slot posted.", "ok");
    loadSessions();
  } catch (error) {
    setStatus(error.message, "error");
  }
});

async function loadSessions() {
  if (!apiBase()) {
    setStatus("Add the API endpoint after deployment.", "");
    renderSessions([]);
    return;
  }

  try {
    const data = await request("/sessions");
    renderSessions(data.sessions || []);
    setStatus(`${data.sessions?.length || 0} study slot(s) ready.`, "ok");
  } catch (error) {
    setStatus(error.message, "error");
  }
}

function renderSessions(sessions) {
  slotsContainer.innerHTML = "";

  if (sessions.length === 0) {
    const empty = document.createElement("p");
    empty.textContent = "No study slots yet.";
    slotsContainer.append(empty);
    return;
  }

  for (const session of sessions) {
    const card = template.content.firstElementChild.cloneNode(true);
    card.querySelector(".module").textContent = session.moduleCode;
    card.querySelector("h3").textContent = session.title;
    card.querySelector(".location").textContent = session.location;
    card.querySelector(".time").textContent = formatTime(session.startsAt);
    card.querySelector(".host").textContent = session.hostName;
    card.querySelector(".seats").textContent = `${session.claimed}/${session.capacity}`;

    const claimButton = card.querySelector(".claim");
    claimButton.disabled = session.claimed >= session.capacity;
    claimButton.textContent = claimButton.disabled ? "Full" : "Claim seat";
    claimButton.addEventListener("click", () => claimSeat(session.id));

    card.querySelector(".delete").addEventListener("click", () => deleteSlot(session.id));
    slotsContainer.append(card);
  }
}

async function claimSeat(id) {
  try {
    await request(`/sessions/${id}/claim`, { method: "PATCH" });
    setStatus("Seat claimed.", "ok");
    loadSessions();
  } catch (error) {
    setStatus(error.message, "error");
  }
}

async function deleteSlot(id) {
  try {
    await request(`/sessions/${id}`, { method: "DELETE" });
    setStatus("Study slot deleted.", "ok");
    loadSessions();
  } catch (error) {
    setStatus(error.message, "error");
  }
}

async function request(path, options = {}) {
  const endpoint = apiBase();
  if (!endpoint) {
    throw new Error("Save the API endpoint first.");
  }

  const apiResponse = await fetch(`${endpoint}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (apiResponse.status === 204) {
    return {};
  }

  const data = await apiResponse.json().catch(() => ({}));
  if (!apiResponse.ok) {
    throw new Error(data.message || "Request failed.");
  }
  return data;
}

function apiBase() {
  return endpointInput.value.trim().replace(/\/$/, "");
}

function formatTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function setStatus(message, type) {
  statusText.textContent = message;
  statusText.className = `status ${type || ""}`.trim();
}

loadSessions();

