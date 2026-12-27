// Streams an Atlas answer, with Stop/Retry, latency and screen-reader updates.
const form = document.getElementById("ask-form");
const transcript = document.getElementById("transcript");
const live = document.getElementById("live-status");
const sendBtn = document.getElementById("send");
const stopBtn = document.getElementById("stop");
const latency = document.getElementById("latency");
let controller = null;
let lastQuestion = "";

function bubble(role, text) {
  const li = document.createElement("li");
  li.className = `msg msg-${role}`;
  li.innerHTML = `<p class="msg-role">${role === "user" ? "You" : "Atlas"}</p>
    <div class="msg-body"></div>`;
  li.querySelector(".msg-body").textContent = text;
  transcript.append(li);
  li.scrollIntoView({ block: "end" });
  return li;
}

function renderSources(li, citations) {
  if (!citations.length) {
    li.insertAdjacentHTML("beforeend",
      '<p class="abstain">No matching documents were found, so this answer ' +
      "is not grounded in Pulse Labs sources.</p>");
    return;
  }
  const details = document.createElement("details");
  details.className = "sources";
  details.open = true;
  details.innerHTML = `<summary>Sources (${citations.length})</summary><ol></ol>`;
  for (const c of citations) {
    const item = document.createElement("li");
    item.textContent = `${c.title} — ${c.section}`;
    details.querySelector("ol").append(item);
  }
  li.append(details);
}

function showError(li, message) {
  li.classList.add("msg-error");
  const p = document.createElement("p");
  p.className = "error";
  p.setAttribute("role", "alert");
  p.textContent = message + " ";
  const retry = document.createElement("button");
  retry.type = "button";
  retry.textContent = "Retry";
  retry.onclick = () => ask(lastQuestion);
  p.append(retry);
  li.append(p);
}

async function ask(question) {
  lastQuestion = question;
  bubble("user", question);
  const li = bubble("assistant", "");
  const body = li.querySelector(".msg-body");
  li.setAttribute("aria-busy", "true");
  live.textContent = "Atlas is answering…";
  sendBtn.disabled = true;
  stopBtn.hidden = false;
  controller = new AbortController();
  const started = performance.now();
  const tick = setInterval(() => {
    latency.textContent = `${((performance.now() - started) / 1000).toFixed(1)} s`;
  }, 100);

  try {
    const payload = new FormData(form); // carries the CSRF token
    payload.set("question", question); // Retry resends the original text
    const res = await fetch(form.action, {
      method: "POST",
      body: payload,
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const events = buffer.split("\n\n");
      buffer = events.pop();
      for (const raw of events) {
        const event = /^event: (.*)$/m.exec(raw)?.[1] ?? "message";
        const data = JSON.parse(/^data: (.*)$/m.exec(raw)[1]);
        if (event === "message") {
          body.textContent += data;
          li.scrollIntoView({ block: "end" });
        }
        if (event === "citations") renderSources(li, data);
      }
    }
    live.textContent = "Answer complete.";
  } catch (err) {
    if (err.name === "AbortError") {
      body.textContent += " [stopped]";
      live.textContent = "Answer stopped.";
    } else {
      showError(li, "Atlas could not finish this answer.");
      live.textContent = "Answer failed.";
    }
  } finally {
    clearInterval(tick);
    li.removeAttribute("aria-busy");
    sendBtn.disabled = false;
    stopBtn.hidden = true;
    controller = null;
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = form.question.value.trim();
  if (q) ask(q);
  form.question.value = "";
});
form.question.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
});
stopBtn.addEventListener("click", () => controller?.abort());
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && controller) controller.abort();
});
