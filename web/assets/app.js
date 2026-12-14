function splitLines(text) {
  return String(text || "")
    .split(/[\n,;\uFF0C\uFF1B]+/)
    .map(function (x) { return x.trim(); })
    .filter(Boolean);
}

function val(id) {
  var el = document.getElementById(id);
  return el ? el.value : "";
}

function setVal(id, value) {
  var el = document.getElementById(id);
  if (!el || value === undefined || value === null) return;
  el.value = String(value);
}

function checked(id) {
  var el = document.getElementById(id);
  return !!(el && el.checked);
}

var PRESETS = {
  openai: { api_base: "https://api.openai.com/v1", model: "gpt-4o-mini" },
  deepseek: { api_base: "https://api.deepseek.com/v1", model: "deepseek-chat" },
  custom: { api_base: "", model: "" }
};

var AI_PROMPT =
  "\u4f60\u662f\u79d1\u7814\u52a9\u624b\u3002\u7528\u6237\u4f1a\u63cf\u8ff0\u81ea\u5df1\u7684\u7814\u7a76\u65b9\u5411\uff08<=200\u5b57\uff09\u3002\n" +
  "\u8bf7\u53ea\u8f93\u51fa\u4e00\u4e2a JSON\uff08\u4e0d\u8981 Markdown\u6807\u9898\u3001\u4e0d\u8981\u89e3\u91ca\uff09\uff0c\u4e14\u53ea\u5305\u542b\u4ee5\u4e0b\u5b57\u6bb5\uff1a\n" +
  "{\n" +
  '  "field": "\u4e2d\u6587\u7814\u7a76\u4e3b\u9898",\n' +
  '  "include": ["english keyword 1", "english keyword 2"],\n' +
  '  "boost": ["optional english boost"],\n' +
  '  "exclude": ["optional english exclude"]\n' +
  "}\n\n" +
  "\u8981\u6c42\uff1a\n" +
  "1) include/boost/exclude \u5fc5\u987b\u662f\u82f1\u6587\u77ed\u8bed\uff08\u7528\u4e8e\u6587\u732e\u68c0\u7d22\u5339\u914d\uff09\n" +
  "2) include \u81f3\u5c11 6 \u4e2a\uff0c\u7d27\u6263\u7528\u6237\u9886\u57df\uff0c\u907f\u514d\u8fc7\u5bbd\n" +
  "3) \u4e0d\u8981\u8f93\u51fa\u8fd0\u884c\u53c2\u6570\uff08\u7bc7\u6570\u3001API\u3001\u5b9a\u65f6\u7b49\uff09\n" +
  "4) \u7528\u6237\u63cf\u8ff0\uff1a";

function applyPreset() {
  var id = val("providerPreset");
  var p = PRESETS[id] || PRESETS.custom;
  if (p.api_base) setVal("apiBase", p.api_base);
  if (p.model) setVal("model", p.model);
}

function buildAiConfig() {
  if ((val("aiMode") || "") === "cursor_sdk") {
    return {
      enabled: checked("aiEnabled"),
      provider: "cursor_sdk",
      model: val("cursorModel").trim() || "composer-2.5",
      script: "summarize.mjs",
      max_chars: 200
    };
  }
  return {
    enabled: checked("aiEnabled"),
    provider: "openai_compatible",
    api_base: val("apiBase").trim() || "https://api.openai.com/v1",
    api_key_env: "AI_API_KEY",
    model: val("model").trim() || "gpt-4o-mini",
    max_chars: 200
  };
}

function secretsNeeded() {
  var parts = [];
  if (checked("aiEnabled")) {
    parts.push((val("aiMode") || "") === "cursor_sdk" ? "CURSOR_API_KEY" : "AI_API_KEY");
  }
  if (checked("wechatEnabled")) parts.push("SERVERCHAN_SENDKEY");
  if (checked("easyScholarEnabled")) parts.push("EASYSCHOLAR_SECRET_KEY");
  return parts;
}

function syncUiHints() {
  var isCursor = (val("aiMode") || "") === "cursor_sdk";
  var openaiBox = document.getElementById("openaiFields");
  var cursorBox = document.getElementById("cursorFields");
  if (openaiBox) openaiBox.style.display = isCursor ? "none" : "";
  if (cursorBox) cursorBox.style.display = isCursor ? "" : "none";

  var needed = secretsNeeded();
  var hint = document.getElementById("aiSecretHint");
  if (hint) {
    hint.textContent = needed.length
      ? ("\u672c\u914d\u7f6e\u9700\u8981\u7684 Secrets\uff1a" + needed.join("\u3001"))
      : "\u5f53\u524d\u672a\u5f00\u542f AI/\u5fae\u4fe1/EasyScholar\uff0c\u53ef\u4e0d\u586b AI \u7c7b Secrets";
  }
  var note = document.getElementById("secretsNote");
  if (note) {
    note.textContent = needed.length
      ? ("GitHub Secrets\uff1a" + needed.join("\u3001") + "\uff08\u8be6\u89c1 README\uff09")
      : "GitHub Secrets\uff1a\u89c1 README\uff08\u5f53\u524d\u65e0\u5fc5\u586b AI/Server\u9171/EasyScholar\uff09";
  }
}

function buildConfig() {
  var include = splitLines(val("includeKeywords"));
  return {
    research_profile: { field: val("field").trim() },
    search: {
      lookback_days: Math.max(7, Math.min(180, parseInt(val("lookbackDays"), 10) || 30)),
      candidate_pool_size: 40,
      final_selection_count: Math.max(1, Math.min(20, parseInt(val("finalCount"), 10) || 5)),
      sources: ["openalex", "pubmed", "europe_pmc", "crossref", "biorxiv_medrxiv", "semantic_scholar"],
      per_source_limit: Math.max(5, Math.min(50, parseInt(val("perSourceLimit"), 10) || 15))
    },
    defense_keywords: {
      include: include.length ? include : ["research topic"],
      boost: splitLines(val("boostKeywords")),
      exclude: splitLines(val("excludeKeywords"))
    },
    modality: { fulltext_confirm: false, mag_terms: [], raw_terms: [] },
    ai: buildAiConfig(),
    priority_journals: splitLines(val("priorityJournals")),
    priority_authors: [],
    delivery: {
      repo_output: "output",
      seen_file: "seen.json",
      seen_expire_days: 90,
      wechat: {
        enabled: checked("wechatEnabled"),
        provider: "serverchan",
        token_env: "SERVERCHAN_SENDKEY",
        title_prefix: val("titlePrefix").trim() || "LitRadar"
      }
    },
    openalex_mailto: "lit-radar@local.invalid",
    ncbi_email: "lit-radar@local.invalid",
    ncbi_tool: "lit_radar_public",
    easyscholar: {
      enabled: checked("easyScholarEnabled"),
      secret_key_env: "EASYSCHOLAR_SECRET_KEY",
      min_interval_sec: 0.55,
      fields: ["sciif5", "sciUp"]
    }
  };
}

function extractJson(text) {
  if (!text) return null;
  var fence = text.match(/```(?:json)?\s*([\s\S]*?)```/);
  var raw = fence ? fence[1] : text;
  var start = raw.indexOf("{");
  var end = raw.lastIndexOf("}");
  if (start < 0 || end <= start) return null;
  try {
    return JSON.parse(raw.slice(start, end + 1));
  } catch (e) {
    return null;
  }
}

function joinList(v) {
  if (Array.isArray(v)) return v.join("\n");
  return String(v || "");
}

function hasOwn(obj, key) {
  return Object.prototype.hasOwnProperty.call(obj, key);
}

function applyAiProfile(obj) {
  if (!obj || typeof obj !== "object") return false;
  var filled = 0;
  if (hasOwn(obj, "field") && obj.field != null && String(obj.field).trim()) {
    setVal("field", obj.field);
    filled += 1;
  }
  if (hasOwn(obj, "include") && obj.include != null) {
    setVal("includeKeywords", joinList(obj.include));
    filled += 1;
  }
  if (hasOwn(obj, "boost") && obj.boost != null) {
    setVal("boostKeywords", joinList(obj.boost));
    filled += 1;
  }
  if (hasOwn(obj, "exclude") && obj.exclude != null) {
    setVal("excludeKeywords", joinList(obj.exclude));
    filled += 1;
  }
  return filled > 0;
}

function render(cfg) {
  var text = JSON.stringify(cfg, null, 2);
  document.getElementById("configOut").textContent = text;
  return text;
}

function generate() {
  if (!val("field").trim()) {
    alert("\u8bf7\u5148\u7c98\u8d34 AI \u7ed3\u679c\uff0c\u6216\u624b\u52a8\u586b\u5199\u7814\u7a76\u4e3b\u9898");
    return null;
  }
  if (!val("includeKeywords").trim()) {
    alert("\u8bf7\u586b\u5199 include \u5173\u952e\u8bcd");
    return null;
  }
  syncUiHints();
  return render(buildConfig());
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    alert("\u5df2\u590d\u5236");
  } catch (e) {
    alert("\u590d\u5236\u5931\u8d25");
  }
}

function downloadText(filename, text) {
  var blob = new Blob([text], { type: "application/json;charset=utf-8" });
  var a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
}

function updateDescCount() {
  var n = Array.from(val("userDesc")).length;
  var el = document.getElementById("descCount");
  if (el) el.textContent = n + "/200";
}

document.getElementById("btnCopyPrompt").addEventListener("click", function () {
  var userDesc = val("userDesc").trim();
  if (Array.from(userDesc).length > 200) {
    alert("\u7814\u7a76\u65b9\u5411\u8bf7\u63a7\u5236\u5728 200 \u5b57\u4ee5\u5185");
    return;
  }
  var text = AI_PROMPT + (userDesc || "\uff08\u8bf7\u7528\u6237\u5728\u6b64\u8865\u5145\u81ea\u5df1\u7684\u7814\u7a76\u65b9\u5411\uff09");
  copyText(text);
});

var lastPasteSig = "";
function setPasteStatus(text) {
  var el = document.getElementById("pasteStatus");
  if (el) el.textContent = text;
}

function tryAutoFillFromPaste() {
  var raw = val("aiPaste").trim();
  if (!raw) {
    lastPasteSig = "";
    setPasteStatus("\u7c98\u8d34\u5408\u6cd5 JSON \u540e\u4f1a\u81ea\u52a8\u586b\u5165\u4e0b\u65b9\u5b57\u6bb5");
    return;
  }
  var obj = extractJson(raw);
  if (!obj) {
    setPasteStatus("\u5c1a\u672a\u8bc6\u522b\u5230\u5b8c\u6574 JSON\uff0c\u7ee7\u7eed\u7c98\u8d34\u6216\u4fee\u6539");
    return;
  }
  var sig = JSON.stringify(obj);
  if (sig === lastPasteSig) return;
  lastPasteSig = sig;
  if (applyAiProfile(obj)) {
    setPasteStatus("\u5df2\u81ea\u52a8\u586b\u5165\u7814\u7a76\u5b57\u6bb5\uff08\u7f3a\u5c11\u7684\u5b57\u6bb5\u5df2\u8df3\u8fc7\uff09");
  } else {
    setPasteStatus("JSON \u5df2\u8bc6\u522b\uff0c\u4f46\u6ca1\u6709\u53ef\u586b\u5165\u7684\u7814\u7a76\u5b57\u6bb5");
  }
}

document.getElementById("aiPaste").addEventListener("input", tryAutoFillFromPaste);
document.getElementById("aiPaste").addEventListener("paste", function () {
  setTimeout(tryAutoFillFromPaste, 0);
});

["aiMode", "aiEnabled", "wechatEnabled", "easyScholarEnabled"].forEach(function (id) {
  var el = document.getElementById(id);
  if (el) el.addEventListener("change", syncUiHints);
});
document.getElementById("providerPreset").addEventListener("change", applyPreset);
document.getElementById("userDesc").addEventListener("input", updateDescCount);
document.getElementById("btnGenerate").addEventListener("click", generate);
document.getElementById("btnCopy").addEventListener("click", function () {
  var t = generate();
  if (t) copyText(t);
});
document.getElementById("btnDownload").addEventListener("click", function () {
  var t = generate();
  if (t) downloadText("config.json", t);
});

var floatTip = document.getElementById("floatTip");
function placeFloatTip(clientX, clientY) {
  if (!floatTip) return;
  var offsetX = 18;
  var offsetY = -16;
  var x = clientX + offsetX;
  var y = clientY + offsetY - floatTip.offsetHeight;
  var pad = 8;
  var maxX = window.innerWidth - floatTip.offsetWidth - pad;
  var maxY = window.innerHeight - floatTip.offsetHeight - pad;
  if (x > maxX) x = Math.max(pad, clientX - floatTip.offsetWidth - offsetX);
  if (y < pad) y = clientY + 20;
  if (y > maxY) y = Math.max(pad, maxY);
  if (x < pad) x = pad;
  floatTip.style.left = x + "px";
  floatTip.style.top = y + "px";
}
document.querySelectorAll("[data-tip]").forEach(function (btn) {
  btn.addEventListener("mouseenter", function (e) {
    if (!floatTip) return;
    floatTip.textContent = btn.getAttribute("data-tip") || "";
    floatTip.classList.add("show");
    placeFloatTip(e.clientX, e.clientY);
  });
  btn.addEventListener("mousemove", function (e) {
    placeFloatTip(e.clientX, e.clientY);
  });
  btn.addEventListener("mouseleave", function () {
    if (!floatTip) return;
    floatTip.classList.remove("show");
  });
  btn.addEventListener("click", function (e) {
    e.preventDefault();
  });
});

document.getElementById("promptPreview").textContent =
  AI_PROMPT + "\uff08\u5728\u6b64\u8865\u5145\u4f60\u7684\u7814\u7a76\u65b9\u5411\uff09";
applyPreset();
syncUiHints();
updateDescCount();
render(buildConfig());
