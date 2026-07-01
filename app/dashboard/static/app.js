const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(JSON.stringify(error, null, 2));
  }
  return response.json();
}

function renderList(id, rows, formatter) {
  const target = $(id);
  target.innerHTML = "";
  if (!rows.length) {
    target.innerHTML = '<div class="item">Nothing here yet.</div>';
    return;
  }
  rows.forEach((row) => {
    const item = document.createElement("div");
    item.className = "item";
    item.textContent = formatter(row);
    target.appendChild(item);
  });
}

async function refresh() {
  const [memories, confirmations, audit, modules] = await Promise.all([
    api("/api/memories"),
    api("/api/confirmations"),
    api("/api/audit?limit=8"),
    api("/api/modules"),
  ]);
  renderList("memories", memories, (m) => `${m.memory_type}: ${m.content}`);
  renderList("confirmations", confirmations, (c) => `${c.risk_level}: ${c.prompt}`);
  renderList("audit", audit, (a) => `${a.created_at} ${a.event_type}`);
  renderList("modules", modules, (m) => `${m.name} - ${m.status}`);
}

$("send").addEventListener("click", async () => {
  const text = $("command").value.trim();
  if (!text) return;
  $("response").textContent = "Thinking locally...";
  try {
    const result = await api("/api/commands", {
      method: "POST",
      body: JSON.stringify({ text, user_id: "local-user", source: "dashboard" }),
    });
    $("response").textContent = JSON.stringify(result, null, 2);
    await refresh();
  } catch (error) {
    $("response").textContent = error.message;
  }
});

refresh().catch((error) => {
  $("response").textContent = error.message;
});
