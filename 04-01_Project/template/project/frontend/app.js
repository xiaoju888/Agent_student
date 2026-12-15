/*
    1. 常量和 DOM 引用
    2. 本地存储：角色、用户、历史对话
    3. 渲染：消息、查询理解、标签、审批卡片、表格、SVG 图表
    4. SSE：meta / node / review / done / error
    5. 发送问题、审批、切换角色/对话
    6. 健康检查、元信息、流程结构、重建索引
    7. 初始化与事件绑定
*/

(() => {
  "use strict";

  const ROLE_KEYS = {
    viewer: "demo-viewer-key",
    analyst: "demo-analyst-key",
    admin: "demo-admin-key",
  };
  const ROLE_LABELS = {
    viewer: "只读访客",
    analyst: "数据分析员",
    admin: "管理员",
  };
  const INTENT_LABELS = {
    data: "查内部数据",
    knowledge: "查指标/规则",
    hybrid: "数据归因",
    chat: "闲聊",
    web: "联网搜索",
  };
  const SQL_SOURCE_LABELS = {
    llm: "大模型生成",
  };
  const SQL_SOURCE_STYLES = {
    llm: "purple",
  };
  const ROUTE_SOURCE_LABELS = {
    llm: "大模型路由",
    fallback: "本地兜底",
    security: "安全策略",
  };
  const RISK_LABELS = {
    low: "低风险",
    medium: "中风险",
    high: "高风险",
  };
  const MODE_LABELS = {
    llm: "大模型驱动",
    degraded: "降级模式",
  };
  const NODE_LABELS = {
    reset: "整理本轮上下文",
    route: "识别问题意图",
    context: "检索企业知识",
    knowledge: "检索知识库",
    make_sql: "生成只读 MySQL",
    guard: "检查 SQL 安全",
    review: "准备人工审批",
    execute: "执行只读查询",
    answer: "生成数据回答",
    chat: "生成回答",
    web: "联网检索",
    reject: "结束请求",
    finalize: "保存对话",
  };
  const STATUS_LABELS = {
    completed: "已完成",
    pending_review: "待审批",
    failed: "失败",
    running: "处理中",
  };
  const STORAGE = {
    threads: "smart_query_threads_v3",
    role: "smart_query_role_v1",
    userId: "smart_query_user_id",
    current: "smart_query_current_thread",
  };
  const TABLE_ROWS = 20;
  const MAX_THREADS = 20;
  const DEFAULT_PLACEHOLDER = "随便问：地区销售额、退款率怎么算、讲个笑话、今天天气…";

  const $ = (id) => document.getElementById(id);
  const els = {
    app: $("app"),
    sidebar: $("sidebar"),
    sidebarBackdrop: $("sidebar-backdrop"),
    menuBtn: $("menu-btn"),
    newChat: $("new-chat"),
    roleSelect: $("role-select"),
    roleHint: $("role-hint"),
    threadList: $("thread-list"),
    graphBtn: $("graph-btn"),
    reindexBtn: $("reindex-btn"),
    healthDot: $("health-dot"),
    healthText: $("health-text"),
    modeBadge: $("mode-badge"),
    welcome: $("welcome"),
    chatScroll: $("chat-scroll"),
    messageList: $("message-list"),
    composerInput: $("composer-input"),
    sendBtn: $("send-btn"),
    threadLabel: $("thread-label"),
    drawer: $("drawer"),
    drawerBackdrop: $("drawer-backdrop"),
    drawerClose: $("drawer-close"),
    drawerContent: $("drawer-content"),
    toast: $("toast"),
  };

  const state = {
    threads: loadThreads(),
    threadId: "",
    messages: [],
    role: loadRole(),
    userId: loadUserId(),
    busy: false,
    pending: false,
    meta: null,
    mermaid: "",
    toastTimer: 0,
    storageWarned: false,
  };

  function loadThreads() {
    try {
      const raw = localStorage.getItem(STORAGE.threads);
      const value = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(value)) return [];
      return value
        .filter((item) => item && typeof item.id === "string" && Array.isArray(item.messages))
        .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0))
        .slice(0, MAX_THREADS);
    } catch (error) {
      return [];
    }
  }

  function loadRole() {
    try {
      const value = localStorage.getItem(STORAGE.role);
      return Object.prototype.hasOwnProperty.call(ROLE_KEYS, value) ? value : "analyst";
    } catch (error) {
      return "analyst";
    }
  }

  function loadUserId() {
    try {
      const saved = localStorage.getItem(STORAGE.userId);
      if (saved) return saved;
    } catch (error) {
      // ignore
    }
    const value = "user-" + Math.random().toString(36).slice(2, 8);
    try {
      localStorage.setItem(STORAGE.userId, value);
    } catch (error) {
      // ignore
    }
    return value;
  }

  function newThreadId() {
    let suffix = "";
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      suffix = window.crypto.randomUUID().replace(/-/g, "").slice(0, 10);
    } else {
      suffix = Math.random().toString(36).slice(2, 12);
    }
    return "web-" + suffix;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function div(className, text) {
    return el("div", className, text);
  }

  function truncate(text, length) {
    const value = String(text === undefined || text === null ? "" : text);
    return value.length > length ? value.slice(0, Math.max(0, length - 1)) + "…" : value;
  }

  function formatTime(timestamp) {
    if (!timestamp) return "";
    const date = new Date(timestamp);
    if (Number.isNaN(date.getTime())) return "";
    const now = new Date();
    const sameDay = date.toDateString() === now.toDateString();
    const pad = (n) => String(n).padStart(2, "0");
    return sameDay
      ? `${pad(date.getHours())}:${pad(date.getMinutes())}`
      : `${date.getMonth() + 1}-${date.getDate()}`;
  }

  function safeStorageSet(key, value) {
    try {
      localStorage.setItem(key, value);
      return true;
    } catch (error) {
      if (!state.storageWarned) {
        state.storageWarned = true;
        showToast("浏览器本地存储空间不足，历史对话可能无法完整保存。");
      }
      return false;
    }
  }

  function forStorage(messages) {
    return messages.map((message) => {
      const copy = {
        role: message.role,
        content: message.content || "",
        ts: message.ts || Date.now(),
      };
      if (message.data && typeof message.data === "object") {
        const data = { ...message.data };
        if (Array.isArray(data.rows)) data.rows = data.rows.slice(0, TABLE_ROWS);
        delete data.progress;
        delete data.approving;
        copy.data = data;
      }
      return copy;
    });
  }

  function persistCurrent() {
    if (!state.messages.length || !state.threadId) return;
    const firstUser = state.messages.find((message) => message.role === "user");
    const title = truncate(
      (firstUser && firstUser.content ? firstUser.content : "新对话").replace(/\s+/g, " ").trim(),
      30
    );
    const existing = state.threads.find((thread) => thread.id === state.threadId);
    const thread = {
      id: state.threadId,
      title: existing && existing.title ? existing.title : title,
      updatedAt: Date.now(),
      messages: forStorage(state.messages),
    };
    state.threads = [thread, ...state.threads.filter((item) => item.id !== state.threadId)]
      .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0))
      .slice(0, MAX_THREADS);
    safeStorageSet(STORAGE.threads, JSON.stringify(state.threads));
    safeStorageSet(STORAGE.current, state.threadId);
  }

  function currentTitle() {
    const firstUser = state.messages.find((message) => message.role === "user");
    return firstUser && firstUser.content ? truncate(firstUser.content, 32) : "新对话";
  }

  function renderThreadList() {
    els.threadList.replaceChildren();
    if (!state.threads.length) {
      els.threadList.appendChild(div("role-hint", "还没有历史对话"));
      return;
    }
    for (const thread of state.threads) {
      const button = el("button", "thread-item" + (thread.id === state.threadId ? " active" : ""));
      button.type = "button";
      button.title = thread.title || "新对话";
      const title = div("thread-title", thread.title || "新对话");
      const time = div("thread-time", formatTime(thread.updatedAt));
      button.append(title, time);
      button.addEventListener("click", () => switchThread(thread.id));
      els.threadList.appendChild(button);
    }
  }

  function updateThreadLabel() {
    els.threadLabel.textContent = currentTitle();
    document.title = state.messages.length
      ? `${currentTitle()} · 智能问数`
      : "智能问数 · 企业数据智能助手";
  }

  function updateComposer() {
    const busyOrPending = state.busy || state.pending;
    els.composerInput.disabled = state.pending;
    els.composerInput.placeholder = state.pending
      ? "请先通过或拒绝人工审批…"
      : state.busy
        ? "正在生成回答，稍后可以继续提问…"
        : DEFAULT_PLACEHOLDER;
    els.sendBtn.disabled = busyOrPending || !els.composerInput.value.trim();
    els.newChat.disabled = busyOrPending;
    els.roleSelect.disabled = busyOrPending;
  }

  function scrollToBottom() {
    requestAnimationFrame(() => {
      els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
    });
  }

  function renderAll(scroll) {
    els.welcome.classList.toggle("hidden", state.messages.length > 0);
    els.messageList.replaceChildren();
    for (const message of state.messages) {
      els.messageList.appendChild(renderMessage(message));
    }
    renderThreadList();
    updateThreadLabel();
    updateComposer();
    if (scroll !== false) scrollToBottom();
  }

  function externalUrl(value) {
    try {
      const url = new URL(String(value || ""));
      return url.protocol === "http:" || url.protocol === "https:" ? url.href : "";
    } catch (error) {
      return "";
    }
  }

  function renderWebResults(items) {
    const list = div("web-results");
    for (const item of items) {
      const href = externalUrl(item && item.url);
      if (!href) continue;
      const link = el("a", "web-result");
      link.href = href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.appendChild(div("web-result-title", item.title || href));
      link.appendChild(div("web-result-url", href));
      if (item.snippet) link.appendChild(div("web-result-snippet", item.snippet));
      list.appendChild(link);
    }
    return list.children.length ? list : null;
  }

  function renderMessage(message) {
    const wrapper = div("message " + (message.role === "user" ? "user" : "assistant"));
    const avatar = div("avatar", message.role === "user" ? "你" : "AI");
    const bubble = div("bubble");
    wrapper.append(avatar, bubble);

    if (message.role === "user") {
      bubble.textContent = message.content || "";
      return wrapper;
    }

    const data = message.data || {};
    const head = div("msg-head");
    head.appendChild(el("span", "msg-name", "智能问数助手"));
    head.appendChild(el("span", "msg-time", formatTime(message.ts)));
    bubble.appendChild(head);

    const chips = renderMetaChips(data);
    if (chips) bubble.appendChild(chips);

    const parsed = splitAnswerPlan(message.content || "", data.query_plan || "");
    if (parsed.plan) {
      const plan = div("query-plan");
      plan.appendChild(el("span", "query-plan-label", "查询理解"));
      plan.appendChild(el("span", "", parsed.plan));
      bubble.appendChild(plan);
    }

    const cleaned = cleanAnswer(parsed.content);
    if (cleaned) {
      bubble.appendChild(renderRichText(cleaned));
    }

    if (data.status === "running") {
      const status = div("stream-status");
      status.appendChild(div("spinner"));
      status.appendChild(el("span", "", data.progress || "正在思考…"));
      const dots = div("typing-dots");
      dots.append(el("i"), el("i"), el("i"));
      status.appendChild(dots);
      bubble.appendChild(status);
    }

    if (data.status === "pending_review") {
      bubble.appendChild(renderReviewCard(message, data));
    }

    if (data.status !== "pending_review") {
      if (data.chart && Array.isArray(data.rows) && data.rows.length) {
        bubble.appendChild(div("block-title", "图表"));
        bubble.appendChild(renderChart(data.chart, data.rows));
      }

      if (Array.isArray(data.rows) && data.rows.length) {
        bubble.appendChild(div("block-title", "数据"));
        bubble.appendChild(
          renderTable(data.rows, data.columns || [], Number(data.row_count) || data.rows.length)
        );
      }

      if (data.sql) {
        const details = el("details", "sql-box");
        details.appendChild(el("summary", "", "查看 SQL"));
        details.appendChild(el("pre", "", data.sql));
        bubble.appendChild(div("block-title", "查询语句"));
        bubble.appendChild(details);
      }

      if (Array.isArray(data.sources) && data.sources.length) {
        bubble.appendChild(div("block-title", "知识来源"));
        const sources = div("sources");
        sources.appendChild(el("span", "sources-label", "检索命中"));
        for (const source of data.sources) {
          sources.appendChild(el("span", "source-chip", source));
        }
        bubble.appendChild(sources);
      }

      if (Array.isArray(data.web_results) && data.web_results.length) {
        const web = renderWebResults(data.web_results);
        if (web) {
          bubble.appendChild(div("block-title", "联网来源"));
          bubble.appendChild(web);
        }
      }
    }

    if (data.error) {
      bubble.appendChild(div("error-box", data.error));
    }

    if (data.status === "failed" && !data.error && !cleaned) {
      bubble.appendChild(div("error-box", "处理失败，请稍后重试。"));
    }

    return wrapper;
  }

  function renderMetaChips(data) {
    const chips = [];
    if (data.intent && INTENT_LABELS[data.intent]) {
      const chip = el("span", "chip blue", INTENT_LABELS[data.intent]);
      if (data.intent_reason) chip.title = data.intent_reason;
      chips.push(chip);
    }
    if (data.route_source && ROUTE_SOURCE_LABELS[data.route_source]) {
      const style = data.route_source === "security" ? "orange" : data.route_source === "fallback" ? "gray" : "green";
      const chip = el("span", "chip " + style, ROUTE_SOURCE_LABELS[data.route_source]);
      chip.title = data.route_source === "security"
        ? "问题触发安全策略，已强制进入数据查询与审批链路"
        : "意图识别来源：" + ROUTE_SOURCE_LABELS[data.route_source];
      chips.push(chip);
    }
    if (data.sql_source && SQL_SOURCE_LABELS[data.sql_source]) {
      const style = SQL_SOURCE_STYLES[data.sql_source] || "gray";
      const chip = el("span", "chip " + style, SQL_SOURCE_LABELS[data.sql_source]);
      chip.title = "这条 SQL 的生成方式：" + SQL_SOURCE_LABELS[data.sql_source];
      chips.push(chip);
    }
    if (data.risk && RISK_LABELS[data.risk]) {
      chips.push(el("span", "chip risk-chip risk-" + data.risk, RISK_LABELS[data.risk]));
    }
    if (data.row_count > 0) {
      chips.push(el("span", "chip", data.row_count + " 行"));
    }
    if (data.status === "pending_review") {
      chips.push(el("span", "chip orange", "待审批"));
    } else if (data.status === "failed") {
      chips.push(el("span", "chip red", "失败"));
    } else if (data.status === "running") {
      chips.push(el("span", "chip gray", "处理中"));
    }
    if (!chips.length) return null;
    const row = div("meta-chips");
    row.append(...chips);
    return row;
  }

  function splitAnswerPlan(text, fallbackPlan) {
    const value = String(text || "");
    const prefix = "查询理解：";
    if (!value.startsWith(prefix)) {
      return { plan: fallbackPlan || "", content: value };
    }
    const boundary = value.indexOf("\n\n");
    const plan = value.slice(prefix.length, boundary === -1 ? undefined : boundary).trim();
    return {
      plan: fallbackPlan || plan,
      content: boundary === -1 ? "" : value.slice(boundary + 2),
    };
  }

  function cleanAnswer(text) {
    const lines = String(text || "").split(/\r?\n/);
    const kept = [];
    let skippingTable = false;
    for (const rawLine of lines) {
      const line = rawLine.trimEnd();
      const trimmed = line.trim();
      if (trimmed.startsWith("|")) {
        skippingTable = true;
        continue;
      }
      if (skippingTable) {
        skippingTable = false;
      }
      if (!trimmed) {
        kept.push("");
        continue;
      }
      if (trimmed.startsWith("问题：")) continue;
      if (trimmed.startsWith("查询理解：")) continue;
      if (trimmed === "查询结果：" || trimmed === "查询结果") continue;
      if (trimmed.startsWith("来源：")) continue;
      if (trimmed === "---") continue;
      kept.push(line);
    }
    return kept.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  }

  function appendInline(parent, text) {
    const parts = String(text || "").split(
      /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https?:\/\/[^)\s]+\))/g
    );
    for (const part of parts) {
      if (!part) continue;
      if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
        parent.appendChild(el("strong", "", part.slice(2, -2)));
      } else if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
        parent.appendChild(el("code", "", part.slice(1, -1)));
      } else {
        const link = part.match(/^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/);
        const href = link ? externalUrl(link[2]) : "";
        if (link && href) {
          const anchor = el("a", "inline-link", link[1]);
          anchor.href = href;
          anchor.target = "_blank";
          anchor.rel = "noopener noreferrer";
          parent.appendChild(anchor);
        } else {
          parent.appendChild(document.createTextNode(part));
        }
      }
    }
  }

  function renderRichText(text) {
    const box = div("answer-text");
    for (const rawLine of String(text || "").split(/\r?\n/)) {
      const line = rawLine.trim();
      if (!line) continue;
      const heading = line.match(/^(#{1,6})\s+(.+)$/);
      if (heading) {
        const level = heading[1].length >= 3 ? "h4" : "h3";
        box.appendChild(el(level, "", heading[2]));
        continue;
      }
      if (line.startsWith("【") && line.endsWith("】")) {
        box.appendChild(div("section-label", line));
        continue;
      }
      const bullet = line.match(/^[-*]\s+(.+)$/);
      if (bullet) {
        const item = div("answer-bullet");
        appendInline(item, bullet[1]);
        box.appendChild(item);
        continue;
      }
      const numbered = line.match(/^(\d+)[.、]\s+(.+)$/);
      if (numbered) {
        const item = div("answer-bullet");
        appendInline(item, numbered[1] + ". " + numbered[2]);
        box.appendChild(item);
        continue;
      }
      const paragraph = el("p");
      appendInline(paragraph, line);
      box.appendChild(paragraph);
    }
    return box;
  }

  function isNumericColumn(rows, column) {
    return rows.some((row) => typeof row[column] === "number" && Number.isFinite(row[column]));
  }

  function formatNumber(value) {
    if (!Number.isFinite(value)) return "—";
    return new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(value);
  }

  function formatCell(value, column) {
    if (value === null || value === undefined) return "—";
    if (typeof value === "number" && Number.isFinite(value)) {
      const text = formatNumber(value);
      return String(column).includes("率") ? text + "%" : text;
    }
    return String(value);
  }

  function renderTable(rows, columns, rowCount) {
    const wrap = div("data-table-wrap");
    const table = el("table", "data-table");
    const cols = Array.isArray(columns) && columns.length
      ? columns
      : rows.length
        ? Object.keys(rows[0])
        : [];
    const numeric = new Set(cols.filter((column) => isNumericColumn(rows, column)));
    const thead = el("thead");
    const headRow = el("tr");
    for (const column of cols) {
      const th = el("th", numeric.has(column) ? "num" : "", column);
      headRow.appendChild(th);
    }
    thead.appendChild(headRow);
    const tbody = el("tbody");
    for (const row of rows.slice(0, TABLE_ROWS)) {
      const tr = el("tr");
      for (const column of cols) {
        const td = el("td", numeric.has(column) ? "num" : "", formatCell(row[column], column));
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    table.append(thead, tbody);
    wrap.appendChild(table);
    const total = Math.max(Number(rowCount) || rows.length, rows.length);
    const shown = Math.min(rows.length, TABLE_ROWS);
    wrap.appendChild(
      div(
        "table-note",
        total > shown
          ? `共 ${total} 行，表格最多展示前 ${shown} 行（本地历史最多保存 ${TABLE_ROWS} 行）。`
          : `共 ${total} 行。`
      )
    );
    return wrap;
  }

  const SVG_NS = "http://www.w3.org/2000/svg";
  const CHART_COLORS = ["#4d6bfe", "#16a085", "#f0a23a", "#8b5cf6", "#e35d8d", "#0f9fb5", "#84a33a", "#d06b3c"];

  function svgNode(name, attrs) {
    const node = document.createElementNS(SVG_NS, name);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        node.setAttribute(key, String(value));
      }
    }
    return node;
  }

  function svgText(parent, text, attrs) {
    const node = svgNode("text", attrs);
    node.textContent = String(text);
    parent.appendChild(node);
    return node;
  }

  function shortNumber(value) {
    if (!Number.isFinite(value)) return "—";
    const abs = Math.abs(value);
    if (abs >= 1e8) return (value / 1e8).toFixed(1).replace(/\.0$/, "") + "亿";
    if (abs >= 1e4) return (value / 1e4).toFixed(1).replace(/\.0$/, "") + "万";
    if (abs >= 1000) return new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 0 }).format(value);
    return new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(value);
  }

  function chartSeries(chart, rows) {
    if (!Array.isArray(rows) || !rows.length) return [];
    const keys = Object.keys(rows[0]);
    const xField = chart && chart.x_field && keys.includes(chart.x_field) ? chart.x_field : keys[0];
    const numeric = keys.filter((key) => isNumericColumn(rows, key));
    const yField =
      chart && chart.y_field && numeric.includes(chart.y_field)
        ? chart.y_field
        : numeric[0] || keys[keys.length - 1];
    if (!xField || !yField) return [];
    return rows
      .map((row) => ({
        label: String(row[xField] === null || row[xField] === undefined ? "—" : row[xField]),
        value: Number(row[yField]),
        raw: row,
      }))
      .filter((item) => Number.isFinite(item.value));
  }

  function renderChart(chart, rows) {
    const card = div("chart-card");
    const series = chartSeries(chart, rows);
    const head = div("chart-head");
    head.appendChild(el("strong", "", chart && chart.title ? chart.title : "数据图表"));
    head.appendChild(el("span", "", `${series.length} 个数据点`));
    if (chart && chart.reason) head.lastChild.title = chart.reason;
    card.appendChild(head);

    if (!series.length) {
      card.appendChild(div("empty-state", "当前数据无法绘制图表。"));
      return card;
    }

    const type = chart && chart.chart_type ? chart.chart_type : "bar";
    if (type === "pie") {
      renderPie(card, series);
    } else if (type === "line") {
      card.appendChild(renderLine(series));
    } else {
      card.appendChild(renderBar(series));
    }
    return card;
  }

  function renderLine(series) {
    const width = 720;
    const height = 280;
    const pad = { left: 52, right: 18, top: 16, bottom: 42 };
    const plotWidth = width - pad.left - pad.right;
    const plotHeight = height - pad.top - pad.bottom;
    const values = series.map((item) => item.value);
    const top = Math.max(...values, 1);
    const bottom = Math.min(...values, 0);
    const span = top - bottom || 1;
    const x = (index) => pad.left + (series.length <= 1 ? plotWidth / 2 : (index / (series.length - 1)) * plotWidth);
    const y = (value) => pad.top + (1 - (value - bottom) / span) * plotHeight;

    const svg = svgNode("svg", {
      class: "chart-svg",
      viewBox: `0 0 ${width} ${height}`,
      role: "img",
      "aria-label": "折线图",
    });
    const title = svgNode("title");
    title.textContent = series.map((item) => `${item.label}：${shortNumber(item.value)}`).join("；");
    svg.appendChild(title);

    for (let index = 0; index <= 4; index += 1) {
      const value = bottom + (span * index) / 4;
      const lineY = y(value);
      svg.appendChild(svgNode("line", { x1: pad.left, y1: lineY, x2: width - pad.right, y2: lineY, class: "grid" }));
      svgText(svg, shortNumber(value), {
        x: pad.left - 8,
        y: lineY + 3,
        "text-anchor": "end",
        class: "axis-text",
      });
    }

    const points = series.map((item, index) => `${x(index)},${y(item.value)}`).join(" ");
    const area = `M ${x(0)} ${pad.top + plotHeight} L ${series
      .map((item, index) => `${x(index)} ${y(item.value)}`)
      .join(" L ")} L ${x(series.length - 1)} ${pad.top + plotHeight} Z`;
    svg.appendChild(
      svgNode("path", { d: area, fill: "rgba(77,107,254,0.08)", stroke: "none" })
    );
    svg.appendChild(
      svgNode("polyline", {
        points,
        fill: "none",
        stroke: "#4d6bfe",
        "stroke-width": 2.4,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
    );

    series.forEach((item, index) => {
      const circle = svgNode("circle", {
        cx: x(index),
        cy: y(item.value),
        r: 3.4,
        fill: "#fff",
        stroke: "#4d6bfe",
        "stroke-width": 2,
      });
      const pointTitle = svgNode("title");
      pointTitle.textContent = `${item.label}：${formatNumber(item.value)}`;
      circle.appendChild(pointTitle);
      svg.appendChild(circle);
    });

    const step = Math.max(1, Math.ceil(series.length / 8));
    series.forEach((item, index) => {
      if (index % step !== 0 && index !== series.length - 1) return;
      svgText(svg, truncate(item.label, 8), {
        x: x(index),
        y: height - 12,
        "text-anchor": "middle",
        class: "axis-text",
      });
    });
    return svg;
  }

  function renderBar(series) {
    const width = 720;
    const height = 302;
    const rotate = series.length > 6;
    const pad = { left: 52, right: 16, top: 16, bottom: rotate ? 78 : 44 };
    const plotWidth = width - pad.left - pad.right;
    const plotHeight = height - pad.top - pad.bottom;
    const values = series.map((item) => item.value);
    const top = Math.max(...values, 1);
    const bottom = Math.min(...values, 0);
    const span = top - bottom || 1;
    const y = (value) => pad.top + (1 - (value - bottom) / span) * plotHeight;
    const slot = plotWidth / series.length;
    const barWidth = Math.max(8, Math.min(58, slot * 0.58));

    const svg = svgNode("svg", {
      class: "chart-svg",
      viewBox: `0 0 ${width} ${height}`,
      role: "img",
      "aria-label": "柱状图",
    });
    const title = svgNode("title");
    title.textContent = series.map((item) => `${item.label}：${shortNumber(item.value)}`).join("；");
    svg.appendChild(title);

    for (let index = 0; index <= 4; index += 1) {
      const value = bottom + (span * index) / 4;
      const lineY = y(value);
      svg.appendChild(svgNode("line", { x1: pad.left, y1: lineY, x2: width - pad.right, y2: lineY, class: "grid" }));
      svgText(svg, shortNumber(value), {
        x: pad.left - 8,
        y: lineY + 3,
        "text-anchor": "end",
        class: "axis-text",
      });
    }

    series.forEach((item, index) => {
      const center = pad.left + slot * (index + 0.5);
      const baseline = y(0);
      const valueY = y(item.value);
      const rectY = Math.min(valueY, baseline);
      const rectHeight = Math.max(1, Math.abs(baseline - valueY));
      const rect = svgNode("rect", {
        x: center - barWidth / 2,
        y: rectY,
        width: barWidth,
        height: rectHeight,
        rx: 4,
        fill: CHART_COLORS[index % CHART_COLORS.length],
        class: "bar",
      });
      const itemTitle = svgNode("title");
      itemTitle.textContent = `${item.label}：${formatNumber(item.value)}`;
      rect.appendChild(itemTitle);
      svg.appendChild(rect);

      if (series.length <= 8) {
        svgText(svg, shortNumber(item.value), {
          x: center,
          y: rectY - 5,
          "text-anchor": "middle",
          class: "value-text",
        });
      }

      const label = truncate(item.label, rotate ? 10 : 7);
      const text = svgText(svg, label, {
        x: center,
        y: height - (rotate ? 22 : 14),
        "text-anchor": rotate ? "end" : "middle",
        class: "axis-text",
      });
      if (rotate) {
        text.setAttribute("transform", `rotate(-32 ${center} ${height - 22})`);
      }
    });
    return svg;
  }

  function polarPoint(cx, cy, radius, angle) {
    const radians = ((angle - 90) * Math.PI) / 180;
    return { x: cx + radius * Math.cos(radians), y: cy + radius * Math.sin(radians) };
  }

  function renderPie(card, series) {
    const positive = series.filter((item) => item.value > 0);
    if (!positive.length) {
      card.appendChild(div("empty-state", "所有指标为 0，无法绘制占比图。"));
      return;
    }
    const width = 560;
    const height = 300;
    const cx = 152;
    const cy = 150;
    const radius = 100;
    const total = positive.reduce((sum, item) => sum + item.value, 0);
    const svg = svgNode("svg", {
      class: "chart-svg",
      viewBox: `0 0 ${width} ${height}`,
      role: "img",
      "aria-label": "占比饼图",
    });
    let angle = 0;
    positive.forEach((item, index) => {
      const fraction = item.value / total;
      const start = polarPoint(cx, cy, radius, angle);
      const endAngle = angle + fraction * 360;
      const end = polarPoint(cx, cy, radius, endAngle);
      const largeArc = fraction > 0.5 ? 1 : 0;
      const path = svgNode("path", {
        d:
          positive.length === 1
            ? `M ${cx - radius} ${cy} A ${radius} ${radius} 0 1 1 ${cx + radius} ${cy} A ${radius} ${radius} 0 1 1 ${cx - radius} ${cy} Z`
            : `M ${cx} ${cy} L ${start.x} ${start.y} A ${radius} ${radius} 0 ${largeArc} 1 ${end.x} ${end.y} Z`,
        fill: CHART_COLORS[index % CHART_COLORS.length],
        stroke: "#fff",
        "stroke-width": 2,
      });
      const title = svgNode("title");
      title.textContent = `${item.label}：${formatNumber(item.value)}（${(fraction * 100).toFixed(1)}%）`;
      path.appendChild(title);
      svg.appendChild(path);
      angle = endAngle;
    });
    svg.append(svgNode("circle", { cx, cy, r: 46, fill: "#fff" }));
    svgText(svg, "合计", { x: cx, y: cy - 7, "text-anchor": "middle", class: "axis-text" });
    svgText(svg, shortNumber(total), {
      x: cx,
      y: cy + 14,
      "text-anchor": "middle",
      class: "value-text",
      "font-size": 13,
      "font-weight": 700,
    });
    card.appendChild(svg);

    const legend = div("chart-legend");
    positive.forEach((item, index) => {
      const row = div("chart-legend-item");
      const dot = div("chart-legend-dot");
      dot.style.background = CHART_COLORS[index % CHART_COLORS.length];
      row.append(dot, el("span", "", `${item.label} · ${(item.value / total * 100).toFixed(1)}%`));
      legend.appendChild(row);
    });
    card.appendChild(legend);
  }

  function renderReviewCard(message, data) {
    const card = div("review-card");
    const review = data.review || {
      question: data.standalone_question || data.original_question || "",
      sql: data.sql || "",
      reasons: data.review_reasons || ["该查询需要人工确认"],
      risk: data.risk || "medium",
      requested_by: "",
    };
    const head = div("review-head");
    head.appendChild(div("review-icon", "!"));
    const headText = div("");
    headText.appendChild(div("review-title", "这次查询需要人工审批"));
    headText.appendChild(div("review-sub", "确认后才会执行 SQL；拒绝则不会读取任何数据。"));
    head.appendChild(headText);
    card.appendChild(head);

    const risk = review.risk || data.risk || "medium";
    if (RISK_LABELS[risk]) {
      const riskRow = div("review-risk");
      riskRow.appendChild(el("span", "chip risk-chip risk-" + risk, RISK_LABELS[risk]));
      if (risk === "high") {
        riskRow.appendChild(el("span", "", "高风险查询只有管理员可以批准执行。"));
      }
      card.appendChild(riskRow);
    }

    const reasons = Array.isArray(review.reasons) ? review.reasons : [];
    if (reasons.length) {
      const list = el("ul", "review-reasons");
      for (const reason of reasons) list.appendChild(el("li", "", reason));
      card.appendChild(list);
    }

    if (review.sql) {
      const details = el("details", "sql-box review-sql");
      details.appendChild(el("summary", "", "查看待执行 SQL"));
      details.appendChild(el("pre", "", review.sql));
      card.appendChild(details);
    }

    const canApprove = state.role === "admin" || (state.role === "analyst" && risk !== "high");
    const owner = review.requested_by || data.user_id || "";
    const notOwner = Boolean(owner && state.userId && owner !== state.userId && state.role !== "admin");
    const approving = data.approving;
    const textarea = el("textarea", "review-comment");
    textarea.placeholder = "审批意见（可选，例如：仅用于内部经营分析）";
    textarea.disabled = Boolean(state.busy || approving || !canApprove || notOwner);
    card.appendChild(textarea);

    const actions = div("review-actions");
    const approve = el("button", "btn btn-primary", approving === "approve" ? "正在执行…" : "同意并执行");
    approve.type = "button";
    approve.disabled = Boolean(state.busy || approving || !canApprove || notOwner);
    const reject = el("button", "btn btn-danger", approving === "reject" ? "正在取消…" : "拒绝");
    reject.type = "button";
    reject.disabled = Boolean(state.busy || approving || notOwner);
    approve.addEventListener("click", () => decideApproval(message, true, textarea.value));
    reject.addEventListener("click", () => decideApproval(message, false, textarea.value));
    actions.append(approve, reject);
    card.appendChild(actions);

    if (approving) {
      card.appendChild(div("review-done", "审批提交中，请稍候…"));
    } else if (state.busy) {
      card.appendChild(div("review-done", "正在接收完整审批信息，请稍候…"));
    } else if (notOwner) {
      card.appendChild(div("review-done", "只能审批自己发起的查询；管理员除外。"));
    } else if (!canApprove) {
      card.appendChild(div("review-done", "当前角色不能批准该查询；可拒绝并在管理员账号下重新发起。"));
    } else {
      card.appendChild(div("review-done", "提示：非管理员即使审批通过，客户信息仍会脱敏。"));
    }
    return card;
  }

  function normalizeResponse(data) {
    const rows = Array.isArray(data.rows) ? data.rows : [];
    const columns =
      Array.isArray(data.columns) && data.columns.length
        ? data.columns
        : rows.length
          ? Object.keys(rows[0])
          : [];
    return {
      status: data.status || "completed",
      intent: data.intent || "",
      intent_reason: data.intent_reason || "",
      route_source: data.route_source || "",
      standalone_question: data.standalone_question || "",
      search_query: data.search_query || "",
      sql: data.sql || "",
      query_plan: data.query_plan || "",
      sql_source: data.sql_source || "",
      rows,
      columns,
      row_count: Number.isFinite(Number(data.row_count)) ? Number(data.row_count) : rows.length,
      chart: data.chart || null,
      sources: Array.isArray(data.sources) ? data.sources : [],
      web_results: Array.isArray(data.web_results) ? data.web_results : [],
      risk: data.risk || "",
      need_review: Boolean(data.need_review),
      approved_by: data.approved_by || "",
      error: data.error || "",
      review: data.review || null,
      review_reasons: Array.isArray(data.review_reasons) ? data.review_reasons : [],
      original_question: data.original_question || "",
      progress: "",
    };
  }

  function applyDone(message, data) {
    const normalized = normalizeResponse(data);
    normalized.resolved_question =
      normalized.standalone_question ||
      (message.data && message.data.resolved_question) ||
      normalized.original_question ||
      "";
    message.data = normalized;
    message.content = data.answer || message.content || "";
    message.ts = Date.now();
  }

  function headers(json) {
    const result = {
      "X-User-Id": state.userId,
    };
    if (json) result["Content-Type"] = "application/json";
    const key = ROLE_KEYS[state.role];
    if (key) result["X-API-Key"] = key;
    return result;
  }

  async function readError(response) {
    try {
      const data = await response.json();
      if (typeof data.detail === "string") return data.detail;
      if (Array.isArray(data.detail)) {
        return data.detail.map((item) => item.msg || JSON.stringify(item)).join("；");
      }
      return data.detail ? JSON.stringify(data.detail) : `请求失败（HTTP ${response.status}）`;
    } catch (error) {
      return `请求失败（HTTP ${response.status}）`;
    }
  }

  function mergeNodeUpdate(message, node, update) {
    const data = message.data;
    if (!update || typeof update !== "object") return;
    if (typeof update.intent === "string") data.intent = update.intent;
    if (typeof update.intent_reason === "string") data.intent_reason = update.intent_reason;
    if (typeof update.route_source === "string") data.route_source = update.route_source;
    if (typeof update.standalone_question === "string") data.standalone_question = update.standalone_question;
    if (typeof update.search_query === "string") data.search_query = update.search_query;
    if (typeof update.sql === "string") data.sql = update.sql;
    if (typeof update.query_plan === "string") data.query_plan = update.query_plan;
    if (typeof update.sql_source === "string") data.sql_source = update.sql_source;
    if (Array.isArray(update.rows)) {
      data.rows = update.rows;
      data.columns = update.rows.length ? Object.keys(update.rows[0]) : [];
      data.row_count = update.rows.length;
    }
    if (Object.prototype.hasOwnProperty.call(update, "chart")) data.chart = update.chart || null;
    if (Array.isArray(update.sources)) data.sources = update.sources;
    if (Array.isArray(update.web_results)) data.web_results = update.web_results;
    if (typeof update.risk === "string") data.risk = update.risk;
    if (typeof update.need_review === "boolean") data.need_review = update.need_review;
    if (typeof update.approved_by === "string") data.approved_by = update.approved_by;
    if (typeof update.error === "string") data.error = update.error;
    if (typeof update.answer === "string" && update.answer) message.content = update.answer;
    if (typeof update.question === "string" && update.question) data.resolved_question = update.question;
    if (Array.isArray(update.review_reasons)) data.review_reasons = update.review_reasons;

    let progress = NODE_LABELS[node] || "处理中";
    if (node === "route" && INTENT_LABELS[update.intent]) {
      progress += `（${INTENT_LABELS[update.intent]}）`;
    }
    if (node === "context" && Array.isArray(update.context_docs)) {
      progress = `检索到 ${update.context_docs.length} 个企业知识片段`;
    }
    if (node === "execute" && Array.isArray(update.rows)) {
      progress = `查询完成，共 ${update.rows.length} 行`;
    }
    if (node === "guard" && !update.error) progress = "安全检查通过";
    if (node === "web" && Array.isArray(update.web_results)) {
      progress = `联网检索到 ${update.web_results.length} 条结果`;
    }
    data.progress = progress;
    data.status = "running";
  }

  function handleStreamEvent(eventName, payload, message) {
    if (!payload || typeof payload !== "object") return;
    if (eventName === "meta") {
      if (payload.thread_id && payload.thread_id !== state.threadId) {
        state.threadId = payload.thread_id;
        safeStorageSet(STORAGE.current, state.threadId);
      }
      return;
    }
    if (eventName === "node") {
      mergeNodeUpdate(message, payload.node || "", payload.update || {});
      renderAll(true);
      return;
    }
    if (eventName === "review") {
      message.data.review = payload.review || message.data.review;
      message.data.status = "pending_review";
      message.data.progress = "等待人工审批";
      state.pending = true;
      renderAll(true);
      return;
    }
    if (eventName === "done") {
      applyDone(message, payload);
      state.busy = false;
      state.pending = payload.status === "pending_review";
      persistCurrent();
      renderAll(true);
      if (state.pending) showToast("查询已暂停，请通过或拒绝审批后继续。");
      return;
    }
    if (eventName === "error") {
      message.data.status = "failed";
      message.data.error = payload.message || "流式请求失败";
      state.busy = false;
      state.pending = false;
      showToast(message.data.error);
      renderAll(true);
    }
  }

  function parseSSEBlock(block, message) {
    let eventName = "message";
    const dataLines = [];
    for (const rawLine of block.split(/\r?\n/)) {
      if (rawLine.startsWith("event:")) eventName = rawLine.slice(6).trim();
      else if (rawLine.startsWith("data:")) dataLines.push(rawLine.slice(5).replace(/^\s/, ""));
    }
    if (!dataLines.length) return;
    let payload;
    try {
      payload = JSON.parse(dataLines.join("\n"));
    } catch (error) {
      console.warn("无法解析 SSE 数据", error);
      return;
    }
    handleStreamEvent(eventName, payload, message);
  }

  async function consumeStream(response, message) {
    if (!response.body) throw new Error("浏览器不支持流式响应。");
    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let boundary = buffer.indexOf("\n\n");
      while (boundary !== -1) {
        const block = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);
        if (block.trim()) parseSSEBlock(block, message);
        boundary = buffer.indexOf("\n\n");
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) parseSSEBlock(buffer, message);
  }

  async function sendQuestion(rawQuestion) {
    const question = String(rawQuestion || "").trim();
    if (!question || state.busy) return;
    if (state.pending) {
      showToast("当前对话有待审批的查询，请先通过或拒绝。");
      return;
    }
    if (!state.threadId) state.threadId = newThreadId();
    els.composerInput.value = "";
    autoGrow();
    const now = Date.now();
    const userMessage = { role: "user", content: question, ts: now };
    const assistantMessage = {
      role: "assistant",
      content: "",
      ts: now + 1,
      data: {
        status: "running",
        intent: "",
        intent_reason: "",
        route_source: "",
        standalone_question: "",
        search_query: "",
        sql: "",
        query_plan: "",
        sql_source: "",
        rows: [],
        columns: [],
        row_count: 0,
        chart: null,
        sources: [],
        web_results: [],
        risk: "",
        need_review: false,
        approved_by: "",
        error: "",
        review: null,
        review_reasons: [],
        original_question: question,
        progress: "正在连接服务…",
      },
    };
    state.messages.push(userMessage, assistantMessage);
    state.busy = true;
    state.pending = false;
    persistCurrent();
    renderAll(true);

    try {
      const response = await fetch("/api/ask/stream", {
        method: "POST",
        headers: headers(true),
        body: JSON.stringify({ question, thread_id: state.threadId }),
      });
      if (!response.ok) {
        throw new Error(await readError(response));
      }
      await consumeStream(response, assistantMessage);
    } catch (error) {
      assistantMessage.data.status = "failed";
      assistantMessage.data.error = error && error.message ? error.message : "网络请求失败";
      showToast(assistantMessage.data.error);
    } finally {
      if (assistantMessage.data.status === "running") {
        assistantMessage.data.status = "failed";
        assistantMessage.data.error = "连接中断，未收到完整结果。";
      }
      state.busy = false;
      state.pending = assistantMessage.data.status === "pending_review";
      persistCurrent();
      renderAll(true);
      if (state.pending) {
        els.composerInput.blur();
      } else if (assistantMessage.data.status !== "failed") {
        els.composerInput.focus();
      }
    }
  }

  async function decideApproval(message, approved, comment) {
    if (state.busy) return;
    if (!message || !message.data || message.data.status !== "pending_review") return;
    state.busy = true;
    message.data.approving = approved ? "approve" : "reject";
    renderAll(true);
    try {
      const response = await fetch(
        `/api/threads/${encodeURIComponent(state.threadId)}/resume`,
        {
          method: "POST",
          headers: headers(true),
          body: JSON.stringify({ approved, comment: String(comment || "").trim() }),
        }
      );
      if (!response.ok) throw new Error(await readError(response));
      const data = await response.json();
      applyDone(message, data);
      message.data.approving = "";
      state.pending = data.status === "pending_review";
      showToast(approved ? "审批已通过，查询已执行。" : "已拒绝执行该查询。");
    } catch (error) {
      message.data.approving = "";
      showToast(error && error.message ? error.message : "审批请求失败");
    } finally {
      state.busy = false;
      state.pending = message.data.status === "pending_review";
      persistCurrent();
      renderAll(true);
      if (!state.pending) els.composerInput.focus();
    }
  }

  async function loadHealth() {
    try {
      const response = await fetch("/api/health");
      if (!response.ok) throw new Error("health");
      const data = await response.json();
      const mode = MODE_LABELS[data.mode] || data.mode || "";
      const parts = [
        data.database || "mysql",
        data.vector_store || "milvus-lite",
        `${data.orders || 0} 订单`,
        `${data.documents || 0} 知识片段`,
        mode,
      ].filter(Boolean);
      els.healthDot.className = data.status === "ok" ? "health-dot ok" : "health-dot warn";
      els.healthText.textContent = parts.join(" · ");
      els.healthText.title = [
        data.vector_store_uri ? `向量库：${data.vector_store_uri}` : "",
        data.web_search ? `联网搜索：${data.web_search}` : "",
        data.error || "",
      ].filter(Boolean).join("\n");
    } catch (error) {
      els.healthDot.className = "health-dot bad";
      els.healthText.textContent = "服务未连接";
    }
  }

  async function loadMeta() {
    try {
      const response = await fetch("/api/meta");
      if (!response.ok) return;
      state.meta = await response.json();
      applyRoleUI();
    } catch (error) {
      // 元信息失败不影响提问
    }
  }

  function applyRoleUI() {
    els.roleSelect.value = state.role;
    const info = state.meta && Array.isArray(state.meta.roles)
      ? state.meta.roles.find((item) => item.role === state.role)
      : null;
    const maxRows = info ? info.max_rows : { viewer: 50, analyst: 100, admin: 200 }[state.role];
    const descriptions = {
      viewer: "只读访客：客户信息脱敏，不能批准执行",
      analyst: "数据分析员：客户信息脱敏，可批准中低风险查询",
      admin: "管理员：可批准高风险查询，界面可见客户明文",
    };
    els.roleHint.textContent = `${descriptions[state.role] || ""}，本环境最多 ${maxRows} 行。`;
    els.reindexBtn.classList.toggle("hidden", state.role !== "admin");
    if (els.modeBadge) {
      const mode = state.meta ? MODE_LABELS[state.meta.mode] : "";
      els.modeBadge.textContent = mode ? `企业版 · ${mode}` : "企业版 · 大模型驱动";
      if (state.meta && state.meta.llm && state.meta.llm.enabled) {
        els.modeBadge.title =
          "已启用 " +
          (state.meta.llm.model || "大模型") +
          "：负责意图识别、MySQL SQL 生成、数据/知识回答和联网结果总结";
      } else {
        els.modeBadge.title = "大模型不可用：数据查询会失败，知识库和联网搜索仍可返回原始结果";
      }
    }
  }

  function setRole(role) {
    if (!Object.prototype.hasOwnProperty.call(ROLE_KEYS, role)) return;
    if (state.busy || state.pending) {
      els.roleSelect.value = state.role;
      showToast("请先完成当前回答或审批，再切换角色。");
      return;
    }
    state.role = role;
    safeStorageSet(STORAGE.role, role);
    applyRoleUI();
    showToast(`已切换为${ROLE_LABELS[role]}，新提问按该角色执行。`);
  }

  function autoGrow() {
    const input = els.composerInput;
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 160) + "px";
    updateComposer();
  }

  function startNewChat() {
    if (state.busy || state.pending) {
      showToast("请先完成当前回答或审批，再开始新对话。");
      return;
    }
    persistCurrent();
    state.threadId = newThreadId();
    state.messages = [];
    state.pending = false;
    state.busy = false;
    safeStorageSet(STORAGE.current, state.threadId);
    els.composerInput.value = "";
    autoGrow();
    renderAll(false);
    closeSidebar();
    els.composerInput.focus();
  }

  function switchThread(threadId) {
    if (state.busy || state.pending) {
      showToast("请先完成当前回答或审批，再切换对话。");
      return;
    }
    if (threadId === state.threadId) {
      closeSidebar();
      return;
    }
    persistCurrent();
    const thread = state.threads.find((item) => item.id === threadId);
    if (!thread) return;
    state.threadId = thread.id;
    state.messages = Array.isArray(thread.messages) ? thread.messages.slice() : [];
    state.busy = false;
    const lastAssistant = [...state.messages].reverse().find((item) => item.role === "assistant");
    state.pending = Boolean(
      lastAssistant && lastAssistant.data && lastAssistant.data.status === "pending_review"
    );
    safeStorageSet(STORAGE.current, state.threadId);
    renderAll(true);
    closeSidebar();
    refreshThreadFromServer(thread.id);
  }

  async function refreshThreadFromServer(threadId) {
    try {
      const response = await fetch(`/api/threads/${encodeURIComponent(threadId)}`);
      if (!response.ok) return;
      const data = await response.json();
      if (state.threadId !== threadId) return;
      let lastAssistant = [...state.messages].reverse().find((item) => item.role === "assistant");
      if (!lastAssistant && Array.isArray(data.messages) && data.messages.length) {
        state.messages = data.messages.map((item, index) => ({
          role: item.role === "human" ? "user" : "assistant",
          content: item.content || "",
          ts: Date.now() + index,
          data: item.role === "ai" ? { status: "completed", rows: [], sources: [] } : undefined,
        }));
        lastAssistant = [...state.messages].reverse().find((item) => item.role === "assistant");
      }
      if (!lastAssistant && (data.status === "pending_review" || data.answer)) {
        const original = data.original_question || "";
        if (!state.messages.length && original) {
          state.messages.push({ role: "user", content: original, ts: Date.now() });
        }
        lastAssistant = {
          role: "assistant",
          content: "",
          ts: Date.now() + 1,
          data: { status: "running", rows: [], sources: [] },
        };
        state.messages.push(lastAssistant);
      }
      if (!lastAssistant) return;
      if (data.status === "pending_review" && data.review) {
        lastAssistant.data = { ...(lastAssistant.data || {}), ...normalizeResponse(data), status: "pending_review" };
        if (!lastAssistant.content) lastAssistant.content = data.answer || "";
        state.pending = true;
        state.busy = false;
        persistCurrent();
        renderAll(true);
      } else if (
        lastAssistant.data &&
        (lastAssistant.data.status === "running" || lastAssistant.data.status === "pending_review")
      ) {
        applyDone(lastAssistant, data);
        state.pending = data.status === "pending_review";
        state.busy = false;
        persistCurrent();
        renderAll(true);
      }
    } catch (error) {
      // 离线或线程已过期时保持本地历史
    }
  }

  function openSidebar() {
    els.app.classList.add("sidebar-open");
  }

  function closeSidebar() {
    els.app.classList.remove("sidebar-open");
  }

  function showToast(message) {
    els.toast.textContent = String(message || "");
    els.toast.classList.add("show");
    window.clearTimeout(state.toastTimer);
    state.toastTimer = window.setTimeout(() => {
      els.toast.classList.remove("show");
    }, 2800);
  }

  async function openDrawer() {
    els.drawer.classList.remove("hidden");
    if (state.mermaid) {
      els.drawerContent.textContent = state.mermaid;
      return;
    }
    els.drawerContent.textContent = "加载中…";
    try {
      const response = await fetch("/api/graph/mermaid");
      if (!response.ok) throw new Error("加载失败");
      const data = await response.json();
      state.mermaid = data.mermaid || "暂无流程结构";
      els.drawerContent.textContent = state.mermaid;
    } catch (error) {
      els.drawerContent.textContent = "流程结构加载失败，请确认服务正在运行。";
    }
  }

  function closeDrawer() {
    els.drawer.classList.add("hidden");
  }

  async function reindexKnowledge() {
    if (state.role !== "admin") {
      showToast("只有管理员可以重建知识库索引。");
      return;
    }
    if (!window.confirm("重建知识库索引会重新读取 knowledge 目录，确定继续吗？")) return;
    els.reindexBtn.disabled = true;
    try {
      const response = await fetch("/api/admin/reindex", {
        method: "POST",
        headers: headers(false),
      });
      if (!response.ok) throw new Error(await readError(response));
      const data = await response.json();
      showToast(`索引已重建，共写入 ${data.documents} 个知识片段。`);
      loadHealth();
    } catch (error) {
      showToast(error && error.message ? error.message : "重建索引失败");
    } finally {
      els.reindexBtn.disabled = false;
    }
  }

  function bindEvents() {
    els.sendBtn.addEventListener("click", () => sendQuestion(els.composerInput.value));
    els.composerInput.addEventListener("input", autoGrow);
    els.composerInput.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
      event.preventDefault();
      sendQuestion(els.composerInput.value);
    });
    document.querySelectorAll(".sample-card").forEach((button) => {
      button.addEventListener("click", () => sendQuestion(button.dataset.question || ""));
    });
    els.newChat.addEventListener("click", startNewChat);
    els.roleSelect.addEventListener("change", () => setRole(els.roleSelect.value));
    els.menuBtn.addEventListener("click", openSidebar);
    els.sidebarBackdrop.addEventListener("click", closeSidebar);
    els.graphBtn.addEventListener("click", openDrawer);
    els.drawerClose.addEventListener("click", closeDrawer);
    els.drawerBackdrop.addEventListener("click", closeDrawer);
    els.reindexBtn.addEventListener("click", reindexKnowledge);
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeDrawer();
        closeSidebar();
      }
    });
    window.addEventListener("beforeunload", persistCurrent);
  }

  function init() {
    els.roleSelect.value = state.role;
    applyRoleUI();

    let threadId = "";
    try {
      threadId = localStorage.getItem(STORAGE.current) || "";
    } catch (error) {
      threadId = "";
    }
    let thread = state.threads.find((item) => item.id === threadId);
    if (!thread && state.threads.length) thread = state.threads[0];
    if (thread) {
      state.threadId = thread.id;
      state.messages = Array.isArray(thread.messages) ? thread.messages.slice() : [];
      const lastAssistant = [...state.messages].reverse().find((item) => item.role === "assistant");
      state.pending = Boolean(
        lastAssistant && lastAssistant.data && lastAssistant.data.status === "pending_review"
      );
    } else {
      state.threadId = newThreadId();
    }
    safeStorageSet(STORAGE.current, state.threadId);

    bindEvents();
    autoGrow();
    renderAll(false);
    loadMeta();
    loadHealth();
    if (thread) refreshThreadFromServer(thread.id);
    els.composerInput.focus();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
