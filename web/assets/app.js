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

// Only research-related fields are requested from external AI.
var AI_PROMPT =
  "\u4f60\u662f\u79d1\u7814\u52a9\u624b\u3002\u7528\u6237\u4f1a\u63cf\u8ff0\u81ea\u5df1\u7684\u7814\u7a76\u65b9\u5411\uff08<=200\u5b57\uff09\u3002\n" +
  "\u8bf7\u53ea\u8f93\u51fa\u4e00\u4e2a JSON\uff08\u4e0d\u8981 Markdown\u6807\u9898\u3001\u4e0d\u8981\u89e3\u91ca\uff09\uff0c\u4e14\u53ea\u5305\u542b\u4ee5\u4e0b\u5b57\u6bb5\uff1a\n" +
  "{\n" +
  '  "field": "\u4e2d\u6587\u7814\u7a76\u4e3b\u9898",\n' +
  '  "field_en": "English topic",\n' +
  '  "include": ["english keyword 1", "english keyword 2"],\n' +
  '  "boost": ["optional english boost"],\n' +
  '  "exclude": ["optional english exclude"]\n' +
  "}\n\n" +
  "\u8981\u6c42\uff1a\n" +
  "1) include/boost/exclude \u5fc5\u987b\u662f\u82f1\u6587\u77ed\u8bed\uff08\u7528\u4e8e\u6587\u732e\u68c0\u7d22\u5339\u914d\uff09\n" +
  "2) include \u81f3\u5c11 6 \u4e2a\uff0c\u7d27\u6263\u7528\u6237\u9886\u57df\uff0c\u907f\u514d\u8fc7\u5bbd\n" +
  "3) \u4e0d\u8981\u8f93\u51fa final_count / lookback_days / api_base / model \u7b49\u8fd0\u884c\u53c2\u6570\n" +
  "4) \u7528\u6237\u63cf\u8ff0\uff1a";

function applyPreset() {
  var id = val("providerPreset");
  var p = PRESETS[id] || PRESETS.custom;
  if (p.api_base) setVal("apiBase", p.api_base);
  if (p.model) setVal("model", p.model);
}

function buildConfig() {
  var include = splitLines(val("includeKeywords"));
  var count = Math.max(1, Math.min(20, parseInt(val("finalCount"), 10) || 5));
  var lookback = Math.max(7, Math.min(180, parseInt(val("lookbackDays"), 10) || 30));
  return {
    research_profile: { field: val("field").trim(), field_en: val("fieldEn").trim() },
    search: {
      lookback_days: lookback,
      candidate_pool_size: 40,
      final_selection_count: count,
      sources: ["openalex", "pubmed", "europe_pmc", "crossref", "biorxiv_medrxiv", "semantic_scholar"],
      per_source_limit: Math.max(5, Math.min(50, parseInt(val("perSourceLimit"), 10) || 15))
    },
    defense_keywords: {
      include: include.length ? include : ["research topic"],
      boost: splitLines(val("boostKeywords")),
      exclude: splitLines(val("excludeKeywords"))
    },
    modality: { fulltext_confirm: false, mag_terms: [], raw_terms: [] },
    ai: {
      enabled: checked("aiEnabled"),
      provider: "openai_compatible",
      api_base: val("apiBase").trim() || "https://api.openai.com/v1",
      api_key_env: "AI_API_KEY",
      model: val("model").trim() || "gpt-4o-mini",
      max_chars: 200
    },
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
      enabled: false,
      secret_key_env: "EASYSCHOLAR_SECRET_KEY",
      min_interval_sec: 0.55,
      fields: ["sciif5", "sciUp"]
    },
    _wizard: {
      push_weekday: val("pushWeekday"),
      push_time_local: val("pushTime") || "07:00",
      timezone: "Asia/Shanghai"
    }
  };
}

function weekdayLabel(id) {
  var map = {
    monday: "\u5468\u4e00",
    tuesday: "\u5468\u4e8c",
    wednesday: "\u5468\u4e09",
    thursday: "\u5468\u56db",
    friday: "\u5468\u4e94",
    saturday: "\u5468\u516d",
    sunday: "\u5468\u65e5"
  };
  return map[id] || id;
}

function buildSteps(cfg) {
  var day = weekdayLabel(cfg._wizard.push_weekday);
  var time = cfg._wizard.push_time_local;
  return [
    "\u5728 GitHub \u7528 Use this template / Fork \u751f\u6210\u4f60\u81ea\u5df1\u7684\u4ed3\u5e93\u526f\u672c",
    "\u4e0b\u8f7d\u672c\u9875 config.json\uff0c\u4e0a\u4f20\u5230\u4ed3\u5e93\u6839\u76ee\u5f55\uff08\u8986\u76d6\uff09",
    "Secrets \u586b\u5199 AI_API_KEY \u4e0e SERVERCHAN_SENDKEY",
    "\u7528 cron-job.org \u5728" + day + " " + time + "\uff08\u4e0a\u6d77\uff09POST \u89e6\u53d1 workflow_dispatch\uff0c\u6216 Actions \u624b\u52a8 Run \u9a8c\u8bc1"
  ];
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
  // Only write keys that exist in the pasted JSON.
  if (hasOwn(obj, "field") && obj.field != null && String(obj.field).trim()) {
    setVal("field", obj.field);
    filled += 1;
  }
  if (hasOwn(obj, "field_en") && obj.field_en != null && String(obj.field_en).trim()) {
    setVal("fieldEn", obj.field_en);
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
  document.getElementById("stepsOut").innerHTML = buildSteps(cfg)
    .map(function (s) { return "<li>" + s + "</li>"; })
    .join("");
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
document.getElementById("btnCopySteps").addEventListener("click", function () {
  var cfg = buildConfig();
  render(cfg);
  copyText(
    buildSteps(cfg)
      .map(function (x, i) { return (i + 1) + ". " + x; })
      .join("\n")
  );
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
updateDescCount();
render(buildConfig());
