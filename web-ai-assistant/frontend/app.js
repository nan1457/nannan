"use strict";

/* 网页 AI 问答助手 —— 前端交互（约 130 行）。
 *
 * 页面数据流：
 *   打开页面 -> loadHistory() 拉取历史渲染成消息
 *   提交问题 -> 立刻显示自己的消息 -> 显示"思考中"占位
 *             -> 调 POST /api/ask -> 成功后换成 AI 回答，失败显示错误条
 */

/* ================= 元素引用 ================= */
const chat = document.querySelector("#chat");
const form = document.querySelector("#ask-form");
const input = document.querySelector("#question-input");
const sendBtn = document.querySelector("#send-btn");
const errorTip = document.querySelector("#error-tip");
const emptyTip = document.querySelector("#empty-tip");
const clearBtn = document.querySelector("#clear-btn");

/* ================= 渲染 ================= */

function addMessage(role, text) {
  // role 是 "user" 或 "ai"，决定气泡靠右还是靠左、什么颜色
  const row = document.createElement("div");
  row.className = role === "user" ? "msg msg-user" : "msg msg-ai";

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  // 用 textContent 而不是 innerHTML：任何内容都按纯文本显示，防止 XSS
  bubble.textContent = text;

  row.appendChild(bubble);
  chat.appendChild(row);
  emptyTip.hidden = true;
  // 新消息出现时自动滚到底部
  row.scrollIntoView({ behavior: "smooth", block: "end" });
  return row;
}

function showError(text) {
  errorTip.textContent = text;
  errorTip.hidden = false;
}

/* ================= API 调用 ================= */

async function askAI(question) {
  const response = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question: question }),
  });
  // HTTP 错误码（422/502/503）也走这里：把后端的 detail 变成可读文案
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.detail || `请求失败（HTTP ${response.status}）`);
  }
  return response.json();
}

async function loadHistory() {
  try {
    const response = await fetch("/api/history");
    const data = await response.json();
    // 后端返回最新在前，展示时倒过来按时间正序追加
    for (const item of data.items.slice().reverse()) {
      addMessage("user", item.question);
      addMessage("ai", item.answer);
    }
  } catch {
    // 历史加载失败不阻塞提问功能
    showError("历史记录加载失败，刷新页面重试");
  }
}

/* ================= 事件绑定 ================= */

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // 阻止表单默认的页面刷新
  const question = input.value.trim();
  if (!question) return;

  errorTip.hidden = true;
  input.value = "";
  addMessage("user", question);

  // 加载态：禁用输入防止重复提交，同时显示"思考中"占位气泡
  sendBtn.disabled = true;
  input.disabled = true;
  const thinking = addMessage("ai", "思考中…");
  thinking.classList.add("thinking");

  try {
    const result = await askAI(question);
    thinking.remove();
    addMessage("ai", result.answer);
  } catch (err) {
    thinking.remove();
    showError(err.message || "网络异常，请稍后再试");
  } finally {
    // 无论成败都恢复输入
    sendBtn.disabled = false;
    input.disabled = false;
    input.focus();
  }
});

clearBtn.addEventListener("click", async () => {
  if (!confirm("确定清空所有问答历史吗？")) return;
  await fetch("/api/history", { method: "DELETE" });
  // 清空消息区，把空提示加回来
  chat.innerHTML = "";
  chat.appendChild(emptyTip);
  emptyTip.hidden = false;
});

/* ================= 首次加载 ================= */
loadHistory();
