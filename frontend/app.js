const API_BASE = "http://localhost:8000";
let messages = [];
let isStreaming = false;

const chatArea = document.getElementById("chatArea");
const messagesContainer = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const input = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const newChatBtn = document.getElementById("newChatBtn");

input.addEventListener("input", () => {
  sendBtn.disabled = !input.value.trim();
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 120) + "px";
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    if (!sendBtn.disabled && !isStreaming) sendMessage();
  }
});

sendBtn.addEventListener("click", sendMessage);
newChatBtn.addEventListener("click", resetChat);
document.querySelectorAll(".suggestion-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    input.value = chip.dataset.query;
    sendBtn.disabled = false;
    sendMessage();
  });
});

function resetChat() {
  messages = [];
  messagesContainer.innerHTML = "";
  welcome.style.display = "block";
  input.value = "";
  sendBtn.disabled = true;
  chatArea.scrollTop = 0;
}

async function sendMessage() {
  const text = input.value.trim();
  if (!text || isStreaming) return;

  welcome.style.display = "none";
  input.value = "";
  sendBtn.disabled = true;
  input.style.height = "auto";

  addMessage(text, "user");
  messages.push({ role: "user", content: text });

  const msgEl = addMessage("", "assistant", true);
  isStreaming = true;

  try {
    const response = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messages: messages.slice(-10),
        stream: true,
      }),
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let fullContent = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split("\n");

      for (const line of lines) {
        if (line.startsWith("data: ") && line !== "data: [DONE]") {
          const content = line.slice(6);
          fullContent += content;
          updateMessage(msgEl, renderMarkdown(fullContent));
          scrollToBottom();
        }
      }
    }

    messages.push({ role: "assistant", content: fullContent });
  } catch (err) {
    updateMessage(msgEl, "❌ 抱歉，我暂时无法回答。请检查服务是否正常运行。");
  } finally {
    isStreaming = false;
    sendBtn.disabled = !input.value.trim();
  }
}

function addMessage(text, role, isLoading = false) {
  const div = document.createElement("div");
  div.className = `message ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "👤" : "🛡️";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  if (isLoading) {
    bubble.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';
  } else if (text) {
    bubble.innerHTML = role === "user" ? escapeHtml(text) : renderMarkdown(text);
  }

  div.appendChild(avatar);
  div.appendChild(bubble);
  messagesContainer.appendChild(div);
  scrollToBottom();
  return bubble;
}

function updateMessage(bubble, html) {
  bubble.innerHTML = html;
}

function renderMarkdown(text) {
  let html = text;
  html = html.replace(/### (.+)/g, "<strong>$1</strong>");
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\n/g, "<br>");
  return html;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function scrollToBottom() {
  requestAnimationFrame(() => {
    chatArea.scrollTop = chatArea.scrollHeight;
  });
}
