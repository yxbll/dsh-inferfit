window.__ModuleLoader__.load({id:'dsh-inferfit',factory:require=>{const module={exports:{}};const exports=module.exports;
var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/app.jsx
var app_exports = {};
__export(app_exports, {
  apply: () => apply,
  inject: () => inject
});
module.exports = __toCommonJS(app_exports);
var import_react10 = __toESM(require("react"), 1);

// src/ui.jsx
var import_react = __toESM(require("react"), 1);
var Studio = (0, import_react.createContext)(null);
var useStudio = () => (0, import_react.useContext)(Studio);
var fmt = (n, d = 1) => Number.isFinite(n) ? n.toFixed(d) : "\u2014";
var clock = (v) => v && Number.isFinite(Date.parse(v)) ? new Date(v).toLocaleTimeString("en-GB", { hour12: false }) : "\u2014";
var duration = (value) => [Math.floor(value / 3600), Math.floor(value % 3600 / 60), Math.floor(value % 60)].map((v) => String(v).padStart(2, "0")).join(":");
var timeLabel = (v) => v ? new Date(v).toLocaleString("sv-SE") : "\u2014";
var bytes = (n) => !n ? "0 B" : n > 1024 ** 3 ? fmt(n / 1024 ** 3, 2) + " GiB" : n > 1024 ** 2 ? fmt(n / 1024 ** 2, 1) + " MiB" : fmt(n / 1024, 1) + " KiB";
var errorText = (msg, t) => ({
  busy: t("\u4E0A\u4E00\u9879\u64CD\u4F5C\u5C1A\u672A\u5B8C\u6210\uFF0C\u8BF7\u7A0D\u540E\u518D\u8BD5\u3002", "Wait for the previous operation to finish."),
  workspace_busy: t("\u53E6\u4E00\u4E2A\u5B9E\u4F8B\u6B63\u5728\u4F7F\u7528\u5DE5\u4F5C\u533A\u3002\u8BF7\u5207\u56DE\u539F\u5DE5\u4F5C\u53F0\uFF0C\u6216\u9000\u51FA\u539F\u5B9E\u4F8B\u540E\u91CD\u8BD5\u3002\u591A\u4E2A DSH \u5B9E\u4F8B\u8BF7\u4F7F\u7528\u4E0D\u540C\u7684 INFERFIT_STUDIO_DIR\u3002", "This workspace is already open. Return to the first host or use a separate INFERFIT_STUDIO_DIR. Keep the lock file."),
  python_missing: t("\u627E\u4E0D\u5230 Python \u89E3\u91CA\u5668\u3002\u8BF7\u68C0\u67E5\u542F\u52A8\u5668\u8DEF\u5F84\u6216 INFERFIT_PYTHON\u3002", "Python not found. Check the launcher or INFERFIT_PYTHON path."),
  python_version: t("\u5F53\u524D Python \u7248\u672C\u8FC7\u4F4E\uFF0C\u9700\u4F7F\u7528 Python 3.10 \u6216\u66F4\u9AD8\u7248\u672C\u3002", "Use Python 3.10 or newer."),
  python_failed: t("Python \u8FDB\u7A0B\u542F\u52A8\u5931\u8D25\u3002\u8BF7\u68C0\u67E5\u89E3\u91CA\u5668\u8DEF\u5F84\u548C\u6267\u884C\u6743\u9650\u3002", "Python could not start. Check the interpreter and permissions."),
  core_missing: t("InferFit \u6838\u5FC3\u6587\u4EF6\u4E0D\u5B8C\u6574\uFF0C\u8BF7\u4F7F\u7528\u6B63\u5F0F\u53D1\u884C\u5305\u91CD\u65B0\u5B89\u88C5\u3002", "Reinstall Studio from a complete release package."),
  consent_expired: t("\u6388\u6743\u8BF7\u6C42\u5DF2\u8FC7\u671F\u3002\u8BF7\u91CD\u65B0\u53D1\u8D77\u64CD\u4F5C\u3002", "Permission request expired. Please retry."),
  access_denied: t("\u672A\u6388\u6743\uFF0C\u64CD\u4F5C\u5DF2\u53D6\u6D88\u3002", "Permission declined. Action cancelled."),
  strata_disabled: t("\u5B9E\u9A8C\u6027\u670D\u52A1\u91CD\u542F\u529F\u80FD\u9ED8\u8BA4\u5173\u95ED\u3002", "Experimental service restarts are disabled by default."),
  workspace_config: t("\u5DE5\u4F5C\u533A\u914D\u7F6E\u683C\u5F0F\u9519\u8BEF\u3002\u8BF7\u4FDD\u7559\u539F\u6587\u4EF6\uFF0C\u68C0\u67E5 desktop.json\u3002", "Invalid workspace settings. Preserve the original desktop.json and check its format."),
  workspace_denied: t("\u5DE5\u4F5C\u533A\u65E0\u6CD5\u8BFB\u5199\u3002\u8BF7\u68C0\u67E5\u76EE\u5F55\u6743\u9650\u3002", "Check workspace read and write permissions."),
  workspace_io: t("\u5DE5\u4F5C\u533A\u8BFB\u5199\u5931\u8D25\u3002\u8BF7\u68C0\u67E5\u5B58\u50A8\u4F4D\u7F6E\u548C\u5269\u4F59\u7A7A\u95F4\u3002", "Workspace I/O failed. Check the storage location and free space."),
  worker_offline: t("InferFit \u6838\u5FC3\u5DF2\u65AD\u5F00\u3002\u8BF7\u91CD\u65B0\u8FDE\u63A5\u5DE5\u4F5C\u533A\u3002", "The InferFit core stopped. Reconnect to the workspace."),
  timeout: t("\u7B49\u5F85\u64CD\u4F5C\u8FD4\u56DE\u8D85\u65F6\uFF0C\u8BF7\u5237\u65B0\u72B6\u6001\u540E\u518D\u8BD5\u3002", "Operation timed out. Refresh before retrying."),
  ssh_dependency: t("\u5BC6\u7801\u767B\u5F55\u9700\u8981\u5728\u63D2\u4EF6 Python \u73AF\u5883\u5B89\u88C5 Paramiko\uFF0C\u6216\u4F7F\u7528 SSH \u516C\u94A5\u3002", "Install Paramiko for password sign-in or use SSH keys."),
  ssh_password: t("\u8BF7\u5728\u670D\u52A1\u5668\u9875\u89E3\u9501\u672C\u6B21\u4F1A\u8BDD\u3002", "Unlock this session on the Servers page."),
  ssh_changed: t("\u4E3B\u673A\u6307\u7EB9\u4E0D\u4E00\u81F4\uFF0C\u8FDE\u63A5\u5DF2\u4E2D\u6B62\u3002", "Host key changed. Connection stopped."),
  ssh_rejected: t("SSH \u62D2\u7EDD\u4E86\u5BC6\u7801\uFF0C\u8BF7\u68C0\u67E5\u8D26\u53F7\u548C\u5BC6\u7801\u3002", "SSH rejected the login."),
  ssh_connection: t("SSH \u8FDE\u63A5\u5931\u8D25\uFF0C\u8BF7\u68C0\u67E5\u4E3B\u673A\u548C\u7AEF\u53E3\u3002", "Check SSH host and port."),
  review: t("\u6B64\u5DE5\u4F5C\u533A\u5904\u4E8E\u53EA\u8BFB\u9A8C\u8BC1\u6A21\u5F0F\u3002", "This workspace is in review mode."),
  forbidden: t("\u8BF7\u4F7F\u7528 DSH \u673A\u4E3B\u4F1A\u8BDD\u6253\u5F00\u5DE5\u4F5C\u53F0\u3002", "Open Studio in the DSH owner session."),
  https_required: t("\u975E\u56DE\u73AF\u8BBF\u95EE\u8BF7\u4F7F\u7528 HTTPS \u6216\u901A\u8FC7\u672C\u673A\u7AEF\u53E3\u8F6C\u53D1\u3002", "Use HTTPS or a loopback tunnel for remote access.")
})[msg] || String(msg).slice(0, 460);
var permit;
var pending;
function listenForPermission(fn) {
  permit = fn;
  return () => {
    if (permit === fn) {
      permit = null;
      pending?.(false);
      pending = null;
    }
  };
}
async function rpc(op, args = {}, retry = true) {
  const r = await fetch(new URL("api/inferfit/studio", document.baseURI), {
    method: "POST",
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    headers: { "Content-Type": "application/json", "X-InferFit-Studio": "2" },
    body: JSON.stringify({ op, args })
  });
  const reply = await r.json().catch(() => null);
  if (retry && reply?.error === "permission_required" && permit && !pending) {
    const allow = await new Promise((resolve) => {
      pending = resolve;
      permit({ scopes: reply.scopes, resolve });
    });
    pending = null;
    await rpc("access.answer", { request: reply.request, allow }, false);
    if (!allow) throw Error("access_denied");
    return rpc(op, args, false);
  }
  if (!r.ok || !reply?.ok) throw Object.assign(new Error(reply?.error || "DSH HTTP " + r.status), { fingerprint: reply?.fingerprint });
  return reply.value;
}
var glyphs = {
  monitor: "M2 12h5l3-8 4 16 3-8h5",
  test: "M9 5H6a2 2 0 0 0-2 2v13a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1V7a2 2 0 0 0-2-2h-3 M9 3h6v4H9z M8 14l3 3 5-6",
  compare: "M3 6h12v4H3z M3 14h18v4H3z",
  servers: "M3 3h18v7H3z M3 14h18v7H3z M7 6.5h.2M7 17.5h.2M14 6.5h3M14 17.5h3",
  models: "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5",
  providers: "M5 5h14v14H5z M9 2v3 M15 2v3 M9 19v3 M15 19v3 M2 9h3 M2 15h3 M19 9h3 M19 15h3 M9 9h6v6H9z",
  api: "M7 7l-5 5 5 5 M17 7l5 5-5 5 M14 3l-4 18",
  history: "M3 12a9 9 0 1 0 2-6 M2 3v5h5 M12 7v5l4 2",
  play: "M6 3v18l14-9z",
  stop: "M5 4h4v16H5zM15 4h4v16h-4z",
  plus: "M12 4v16M4 12h16",
  download: "M3 16v4h18v-4 M12 2v13 M7 10l5 5 5-5",
  upload: "M3 16v4h18v-4 M12 15V2 M7 7l5-5 5 5",
  bolt: "M13 2L4 14h7l-1 8 10-13h-8z",
  chart: "M3 20V4M3 20h18M8 16v-4M13 16V6M18 16v-7",
  gpu: "M2 5h20v12H2zM6 20h9M14 10h4M14 13h4M11 11a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  ram: "M2 6h20v12H2zM6 10v4M10 10v4M14 10v4M18 10v4",
  x: "M6 6l12 12M6 18L18 6",
  arrow: "M4 12h16M14 6l6 6-6 6",
  back: "M20 12H4M10 6l-6 6 6 6",
  edit: "M4 15L16 3l5 5L9 20l-6 1z M13 6l5 5",
  copy: "M9 9h12v12H9z M15 6V3H3v12h3",
  check: "M4 12l5 5L20 6",
  folder: "M2 6h8l2 2h10v12H2zM2 9V4h7l2 2",
  expand: "M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6"
};
function Icon({ name, size = 17 }) {
  return /* @__PURE__ */ import_react.default.createElement("svg", { width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.8", strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": "true" }, /* @__PURE__ */ import_react.default.createElement("path", { d: glyphs[name] || glyphs.monitor }));
}
function Btn({ icon, children, kind = "", ...rest }) {
  return /* @__PURE__ */ import_react.default.createElement("button", { type: "button", className: "btn " + kind, ...rest }, icon && /* @__PURE__ */ import_react.default.createElement(Icon, { name: icon }), children);
}
function Heading({ title, sub, children }) {
  return /* @__PURE__ */ import_react.default.createElement(import_react.default.Fragment, null, /* @__PURE__ */ import_react.default.createElement("div", { className: "bar heading" }, /* @__PURE__ */ import_react.default.createElement("h2", null, title), /* @__PURE__ */ import_react.default.createElement("div", { className: "row" }, children)), sub && /* @__PURE__ */ import_react.default.createElement("p", { className: "sub" }, sub));
}
function Field({ name, hint, children, wide }) {
  return /* @__PURE__ */ import_react.default.createElement("label", { className: "field" + (wide ? " wide" : "") }, /* @__PURE__ */ import_react.default.createElement("span", null, name), children, hint && /* @__PURE__ */ import_react.default.createElement("small", null, hint));
}
function NumberBox({ label, value, onChange, min = 1, max = 65535, step = 1, hint }) {
  return /* @__PURE__ */ import_react.default.createElement(Field, { name: label, hint }, /* @__PURE__ */ import_react.default.createElement(
    "input",
    {
      type: "number",
      value: value ?? "",
      min,
      max,
      step,
      onChange: (e) => onChange(e.target.value === "" ? "" : Number(e.target.value))
    }
  ));
}
function Checkbox({ value, onChange, children, disabled }) {
  return /* @__PURE__ */ import_react.default.createElement("label", { className: "check" }, /* @__PURE__ */ import_react.default.createElement("input", { type: "checkbox", disabled, checked: !!value, onChange: (e) => onChange(e.target.checked) }), children);
}
function Empty({ icon = "folder", title, desc, children }) {
  return /* @__PURE__ */ import_react.default.createElement("div", { className: "empty" }, /* @__PURE__ */ import_react.default.createElement("div", { className: "emptyIcon" }, /* @__PURE__ */ import_react.default.createElement(Icon, { name: icon, size: 27 })), /* @__PURE__ */ import_react.default.createElement("h3", null, title), /* @__PURE__ */ import_react.default.createElement("p", null, desc), /* @__PURE__ */ import_react.default.createElement("div", { className: "row" }, children));
}
function Notice({ children, tone = "" }) {
  return /* @__PURE__ */ import_react.default.createElement("div", { role: "status", className: "notice " + tone }, children);
}
function Modal({ title, onClose, children }) {
  const ref = (0, import_react.useRef)(null);
  const { t } = useStudio();
  (0, import_react.useEffect)(() => {
    const d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return /* @__PURE__ */ import_react.default.createElement("dialog", { className: "ifdialog", ref, onCancel: (e) => {
    e.preventDefault();
    onClose();
  } }, /* @__PURE__ */ import_react.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react.default.createElement("h3", null, title), /* @__PURE__ */ import_react.default.createElement(Btn, { icon: "x", title: t("\u5173\u95ED", "Close"), onClick: onClose })), children);
}
function Picker({ accept, onPick, children, kind }) {
  const ref = (0, import_react.useRef)(null);
  return /* @__PURE__ */ import_react.default.createElement(import_react.default.Fragment, null, /* @__PURE__ */ import_react.default.createElement("input", { type: "file", hidden: true, ref, accept, onChange: (e) => {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (f) onPick(f);
  } }), /* @__PURE__ */ import_react.default.createElement(Btn, { icon: "upload", kind, onClick: () => ref.current.click() }, children));
}
function save(data, name, mime = "text/plain;charset=utf-8") {
  const a = document.createElement("a"), url = URL.createObjectURL(new Blob([data], { type: mime }));
  a.download = name;
  a.href = url;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5e3);
}
function saveFile(item) {
  const data = Uint8Array.from(atob(item.content), (c) => c.charCodeAt(0));
  save(data, item.file, "application/octet-stream");
}
async function asBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}
function csv(header, rows, name) {
  const cell = (v) => {
    let text = String(v ?? "");
    if (typeof v === "string" && /^\s*[=+\-@]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  save("\uFEFF" + [header, ...rows].map((row) => row.map(cell).join(",")).join("\r\n") + "\r\n", name, "text/csv;charset=utf-8");
}

// src/monitor.jsx
var import_react2 = __toESM(require("react"), 1);

// src/examples.js
function sampleTrace() {
  const data = [];
  for (let i = 0; i < 120; i++) {
    const phase = i % 40, run = Math.floor(i / 40);
    const busy = phase > 4 && phase < 35;
    const loading = phase >= 3 && phase <= 10;
    const jitter = Math.sin(i * 1.73) + Math.sin(i * 0.63);
    const gpu = busy ? 85 + 4 * run + 2 * jitter : 4 + jitter;
    const cpu = loading ? 58 + 5 * run + 4 * jitter : busy ? 29 + 5 * Math.sin(i * 0.46) + 2 * jitter : 7 + jitter;
    data.push({
      at: new Date(17357256e5 + 2e3 * i).toISOString(),
      cpu_pct: cpu,
      busy_core_pct: Math.min(100, 1.36 * cpu),
      gpu_pct: gpu,
      ram_mib: 12800 + run * 640 + 53 * jitter,
      ram_pct: (12800 + run * 640 + 53 * jitter) / 327.68,
      vram_mib: (i > 2 ? 12288 : 4096) + run * 768,
      vram_pct: ((i > 2 ? 12288 : 4096) + run * 768) / 163.84,
      memory_active_pct: gpu * 0.76,
      temp_c: 52 + run * 4 + (busy ? 10 : 4) + Math.round(jitter),
      power_w: 36 + gpu * 1.75 + 2 * jitter,
      sm_mhz: busy ? 2055 + 15 * Math.round(jitter) : 720,
      rx_mb_s: loading ? 1180 + 80 * jitter : busy ? 114 + 14 * jitter : 10 + jitter,
      tx_mb_s: busy ? 82 + 6 * jitter : 11
    });
  }
  return data;
}

// src/monitor.jsx
var mint = "#52e2ba";
var blue = "#76acff";
var gold = "#ffbd67";
var purple = "#bc98ff";
var fields = [
  ["cpu_pct", "CPU", "%", mint],
  ["gpu_pct", "GPU", "%", blue],
  ["ram_pct", "RAM", "%", purple],
  ["vram_pct", "VRAM", "%", gold],
  ["temp_c", "GPU \xB0C", "\xB0C", gold],
  ["power_w", "GPU W", "W", mint],
  ["sm_mhz", "SM", "MHz", blue],
  ["rx_mb_s", "PCIe RX", "MB/s", purple],
  ["tx_mb_s", "PCIe TX", "MB/s", blue],
  ["busy_core_pct", "CPU Max", "%", mint],
  ["memory_active_pct", "GPU Memory I/O", "%", gold],
  ["ram_mib", "RAM", "MiB", purple],
  ["vram_mib", "VRAM", "MiB", gold],
  ["swap_mib", "Swap", "MiB", mint],
  ["pcie_gen", "PCIe Gen", "", blue],
  ["pcie_width", "PCIe width", "", purple]
];
function exportSamples(rows) {
  const keys = fields.map((f) => f[0]);
  csv(["timestamp_utc", ...keys], rows.map((r) => [new Date(r.at).toISOString(), ...keys.map((k) => r[k])]), "inferfit-sensors.csv");
}
function downsample(rows) {
  if (rows.length <= 1e3) return rows;
  const points = [], step = Math.ceil(rows.length / 480);
  for (let i = 0; i < rows.length; i += step) {
    const bucket = rows.slice(i, i + step);
    const total = (s) => (s.gpu_pct || 0) + (s.cpu_pct || 0);
    let low = 0, high = 0;
    for (let j = 1; j < bucket.length; j++) {
      if (total(bucket[j]) < total(bucket[low])) low = j;
      if (total(bucket[j]) > total(bucket[high])) high = j;
    }
    for (const j of /* @__PURE__ */ new Set([Math.min(low, high), Math.max(low, high)])) points.push(bucket[j]);
  }
  if (points.at(-1) !== rows.at(-1)) points.push(rows.at(-1));
  return points;
}
function Chart({ rows, series, mini = false }) {
  const { t } = useStudio(), id = (0, import_react2.useId)().replace(/[^a-zA-Z0-9]/g, "");
  const [pos, setPos] = (0, import_react2.useState)(null);
  const n = rows.length, left = mini ? 0 : 35, top = mini ? 5 : 10, height = mini ? 90 : 153, width = mini ? 400 : 535;
  const vals = series.flatMap(([key]) => rows.map((r) => r[key]).filter(Number.isFinite));
  const high = mini ? Math.max(1, ...vals) * 1.06 : 100;
  const low = mini && vals.length ? Math.max(0, Math.min(...vals) * 0.91) : 0;
  const x = (i) => left + width * (n < 2 ? 0.5 : i / (n - 1)), y = (v) => top + height * (1 - Math.min(1, Math.max(0, (v - low) / (high - low))));
  const focusIndex = n && pos != null ? Math.round(pos * (n - 1)) : null;
  const cursor = rows[focusIndex];
  const move = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    setPos(Math.min(1, Math.max(0, ((e.clientX - box.left) / box.width * (mini ? 400 : 580) - left) / width)));
  };
  return /* @__PURE__ */ import_react2.default.createElement("div", { className: "chart" + (mini ? " mini" : ""), onPointerMove: move, onPointerLeave: () => setPos(null) }, /* @__PURE__ */ import_react2.default.createElement("svg", { viewBox: mini ? "0 0 400 100" : "0 0 580 191", preserveAspectRatio: "none", role: "img", "aria-label": series.map((s) => s[1]).join(" / ") }, !mini && [0, 25, 50, 75, 100].map((v) => /* @__PURE__ */ import_react2.default.createElement("g", { key: v }, /* @__PURE__ */ import_react2.default.createElement("path", { stroke: "#2c3a4c", strokeWidth: "1", d: "M35 " + y(v) + "h535", vectorEffect: "non-scaling-stroke" }), /* @__PURE__ */ import_react2.default.createElement("text", { fill: "#8fa3bc", fontSize: "13", textAnchor: "end", x: "28", y: y(v) + 4 }, v))), series.map(([k, label, unit, color], idx) => {
    const key = id + idx, segments = [];
    let segment = [];
    rows.forEach((r, i) => {
      if (!Number.isFinite(r[k])) {
        segment = [];
        return;
      }
      if (!segment.length) segments.push(segment);
      segment.push([x(i), y(r[k])]);
    });
    return /* @__PURE__ */ import_react2.default.createElement("g", { key: k }, /* @__PURE__ */ import_react2.default.createElement("defs", null, /* @__PURE__ */ import_react2.default.createElement("linearGradient", { id: key, x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, /* @__PURE__ */ import_react2.default.createElement("stop", { offset: "0%", stopColor: color, stopOpacity: ".23" }), /* @__PURE__ */ import_react2.default.createElement("stop", { offset: "100%", stopColor: color, stopOpacity: ".015" }))), segments.map((seg, j) => {
      const str = seg.map(([a, b]) => a.toFixed(1) + "," + b.toFixed(1)).join(" ");
      const last = seg.at(-1);
      return /* @__PURE__ */ import_react2.default.createElement("g", { key: j }, /* @__PURE__ */ import_react2.default.createElement("polygon", { points: str + " " + last[0] + "," + (height + top) + " " + seg[0][0] + "," + (height + top), fill: "url(#" + key + ")" }), /* @__PURE__ */ import_react2.default.createElement("polyline", { points: str, stroke: color, vectorEffect: "non-scaling-stroke", strokeWidth: mini ? 1.5 : 2, fill: "none", strokeLinejoin: "round" }), (!mini || seg.length === 1) && /* @__PURE__ */ import_react2.default.createElement("circle", { cx: last[0], cy: last[1], r: "3.5", fill: color }));
    }));
  }), cursor && /* @__PURE__ */ import_react2.default.createElement("path", { d: "M" + x(focusIndex) + " " + top + "v" + height, stroke: "#d4dceb", strokeDasharray: "4,4", vectorEffect: "non-scaling-stroke" }), !mini && n > 1 && [0, 0.5, 1].map((x2, i) => /* @__PURE__ */ import_react2.default.createElement("text", { key: x2, textAnchor: ["start", "middle", "end"][i], x: 35 + 535 * x2, y: "185", fontSize: "13", fill: "#8fa3bc" }, clock(rows[Math.round(x2 * (n - 1))].at)))), !vals.length && /* @__PURE__ */ import_react2.default.createElement("div", { className: "none" }, mini ? "\u2014" : t("\u6682\u65E0\u6709\u6548\u8BFB\u6570", "No readings")), cursor && /* @__PURE__ */ import_react2.default.createElement("div", { className: "tip", style: pos > 0.53 ? { right: (1 - pos) * 100 + "%" } : { left: pos * 100 + "%" } }, clock(cursor.at), series.map(([k, label, unit, c]) => /* @__PURE__ */ import_react2.default.createElement("div", { key: k, style: { color: c, whiteSpace: "nowrap" } }, label, "\u3000", fmt(cursor[k]), " ", unit))));
}
function Dashboard({ points, cores = {}, hw = {} }) {
  const { t } = useStudio();
  const last = points.at(-1) || {}, rows = downsample(points);
  const gpu = hw.gpus?.find((g) => g.index === (hw.gpu_index ?? 0));
  const memory2 = (v, total) => Number.isFinite(v) ? fmt(v / 1024, 2) + (total ? " / " + fmt(total, 1) : "") + " GiB" : "\u2014";
  const cards = [
    ["CPU", "providers", t("\u6700\u5FD9\u6838\u5FC3", "Busiest core") + " " + fmt(last.busy_core_pct) + "%"],
    ["GPU", "gpu", t("\u663E\u5B58\u6D3B\u52A8", "VRAM activity") + " " + fmt(last.memory_active_pct) + "%"],
    [t("\u7CFB\u7EDF\u5185\u5B58", "System RAM"), "ram", memory2(last.ram_mib, hw.ram_gib)],
    [t("\u663E\u5B58", "VRAM"), "gpu", memory2(last.vram_mib, gpu?.total_gib)]
  ];
  return /* @__PURE__ */ import_react2.default.createElement(import_react2.default.Fragment, null, /* @__PURE__ */ import_react2.default.createElement("div", { className: "grid4" }, cards.map(([name, icon, note], i) => {
    const [key, , , color] = fields[i], v = last[key];
    return /* @__PURE__ */ import_react2.default.createElement("article", { key, className: "card kpi" }, /* @__PURE__ */ import_react2.default.createElement("div", { className: "inline" }, /* @__PURE__ */ import_react2.default.createElement("span", { style: { color } }, /* @__PURE__ */ import_react2.default.createElement(Icon, { name: icon })), name), /* @__PURE__ */ import_react2.default.createElement("div", { className: "large" }, fmt(v), Number.isFinite(v) ? " %" : ""), /* @__PURE__ */ import_react2.default.createElement("div", { className: "gauge" }, /* @__PURE__ */ import_react2.default.createElement("div", { style: { width: Math.min(100, Math.max(0, v || 0)) + "%", background: color } })), /* @__PURE__ */ import_react2.default.createElement("small", { title: note }, note));
  })), /* @__PURE__ */ import_react2.default.createElement("div", { className: "grid" }, [[t("\u5904\u7406\u5668\u8D1F\u8F7D", "Processor load"), fields.slice(0, 2)], [t("\u5185\u5B58\u5360\u7528", "Memory usage"), fields.slice(2, 4)]].map(([name, series]) => /* @__PURE__ */ import_react2.default.createElement("article", { className: "panel", key: name }, /* @__PURE__ */ import_react2.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react2.default.createElement("h3", null, name), /* @__PURE__ */ import_react2.default.createElement("div", { className: "row legend" }, series.map(([k, label, unit, c]) => /* @__PURE__ */ import_react2.default.createElement("span", { key: k, style: { color: c } }, /* @__PURE__ */ import_react2.default.createElement("i", { className: "dot" }), label)))), /* @__PURE__ */ import_react2.default.createElement(Chart, { rows, series })))), /* @__PURE__ */ import_react2.default.createElement("div", { className: "grid4" }, [t("GPU \u6E29\u5EA6", "GPU temperature"), t("\u677F\u5361\u529F\u8017", "Board power"), t("\u6838\u5FC3\u9891\u7387", "SM clock"), "PCIe RX"].map((name, i) => {
    const f = fields[i + 4];
    return /* @__PURE__ */ import_react2.default.createElement("article", { className: "card sensor", key: name }, /* @__PURE__ */ import_react2.default.createElement("small", null, name), /* @__PURE__ */ import_react2.default.createElement("b", null, fmt(last[f[0]], i === 2 ? 0 : 1), " ", f[2]), /* @__PURE__ */ import_react2.default.createElement(Chart, { mini: true, rows, series: [f] }));
  })), /* @__PURE__ */ import_react2.default.createElement("details", { className: "details" }, /* @__PURE__ */ import_react2.default.createElement("summary", null, t("\u4F20\u611F\u5668\u660E\u7EC6\u4E0E\u6838\u5FC3\u8D1F\u8F7D", "Sensor details and CPU cores"), " \xB7 ", points.length, " ", t("\u4E2A\u91C7\u6837\u70B9", "samples")), /* @__PURE__ */ import_react2.default.createElement("div", { className: "table" }, /* @__PURE__ */ import_react2.default.createElement("table", null, /* @__PURE__ */ import_react2.default.createElement("thead", null, /* @__PURE__ */ import_react2.default.createElement("tr", null, /* @__PURE__ */ import_react2.default.createElement("th", null, t("\u4F20\u611F\u5668", "Sensor")), /* @__PURE__ */ import_react2.default.createElement("th", null, t("\u5F53\u524D", "Latest")), /* @__PURE__ */ import_react2.default.createElement("th", null, t("\u6700\u5C0F\u503C", "Min")), /* @__PURE__ */ import_react2.default.createElement("th", null, t("\u5E73\u5747\u503C", "Mean")), /* @__PURE__ */ import_react2.default.createElement("th", null, t("\u5CF0\u503C", "Peak")))), /* @__PURE__ */ import_react2.default.createElement("tbody", null, fields.map(([key, label, unit]) => {
    const values = points.map((r) => r[key]).filter(Number.isFinite);
    return /* @__PURE__ */ import_react2.default.createElement("tr", { key }, /* @__PURE__ */ import_react2.default.createElement("td", null, label, " \xB7 ", unit), /* @__PURE__ */ import_react2.default.createElement("td", null, fmt(last[key])), /* @__PURE__ */ import_react2.default.createElement("td", null, values.length ? fmt(Math.min(...values)) : "\u2014"), /* @__PURE__ */ import_react2.default.createElement("td", null, fmt(values.reduce((a, b) => a + b, 0) / values.length)), /* @__PURE__ */ import_react2.default.createElement("td", null, values.length ? fmt(Math.max(...values)) : "\u2014"));
  })))), /* @__PURE__ */ import_react2.default.createElement("div", { className: "chips" }, Object.entries(cores).map(([key, value]) => /* @__PURE__ */ import_react2.default.createElement("span", { className: "pill", key }, key, " \xB7 ", fmt(value), "%")))));
}
function Billing() {
  const { s, t, live, invoke, busy, notify } = useStudio();
  const [period, setPeriod] = (0, import_react2.useState)("session"), [rate, setRate] = (0, import_react2.useState)(s.rate), [fixed, setFixed] = (0, import_react2.useState)(s.fixed);
  const [channel, setChannel] = (0, import_react2.useState)(s.fixed ? "fixed" : "gpu");
  const bill = live.ledger[channel][period];
  const active = s.fixed ? "fixed" : "gpu", summary = live.ledger[active].session;
  const yuan = (b) => b.seconds ? "\xA5 " + fmt(b.cost, 6) : "\u2014";
  return /* @__PURE__ */ import_react2.default.createElement("details", { className: "details" }, /* @__PURE__ */ import_react2.default.createElement("summary", null, /* @__PURE__ */ import_react2.default.createElement("span", { className: "accent" }, t("\u7535\u8D39\u7EDF\u8BA1", "Electricity"), "\u3000", yuan(summary)), "\u3000", /* @__PURE__ */ import_react2.default.createElement("small", null, active === "fixed" ? t("\u6574\u673A\u4F30\u7B97", "System estimate") : t("GPU \u677F\u5361\u5B9E\u6D4B", "GPU board"), "\u3000\xB7\u3000", duration(summary.seconds), "\u3000\xB7\u3000\xA5 ", s.rate, "/kWh")), /* @__PURE__ */ import_react2.default.createElement("div", { className: "stack" }, /* @__PURE__ */ import_react2.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react2.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react2.default.createElement("select", { value: channel, "aria-label": t("\u7535\u8D39\u6765\u6E90", "Power source"), onChange: (e) => setChannel(e.target.value) }, /* @__PURE__ */ import_react2.default.createElement("option", { value: "gpu" }, t("GPU \u677F\u5361\u5B9E\u6D4B", "GPU board")), /* @__PURE__ */ import_react2.default.createElement("option", { value: "fixed" }, t("\u6574\u673A\u56FA\u5B9A\u529F\u7387\u4F30\u7B97", "Fixed system estimate"))), /* @__PURE__ */ import_react2.default.createElement("select", { value: period, "aria-label": t("\u7EDF\u8BA1\u8303\u56F4", "Billing period"), onChange: (e) => setPeriod(e.target.value) }, [["session", "\u672C\u6B21\u4F1A\u8BDD", "Session"], ["day", "\u4ECA\u5929", "Today"], ["month", "\u672C\u6708", "Month"], ["all", "\u7D2F\u8BA1", "All time"]].map(([k, c, e]) => /* @__PURE__ */ import_react2.default.createElement("option", { key: k, value: k }, t(c, e))))), /* @__PURE__ */ import_react2.default.createElement(Btn, { icon: "download", disabled: !!busy, onClick: () => invoke("energy.export", {}, saveFile, { sync: false }) }, t("\u5BFC\u51FA\u8D26\u5355", "Export bill"))), /* @__PURE__ */ import_react2.default.createElement("div", { className: "grid4" }, [[t("\u7D2F\u8BA1\u7535\u8D39", "Cost"), yuan(bill)], [t("\u8986\u76D6\u65F6\u95F4", "Time"), duration(bill.seconds)], [t("\u7535\u91CF", "Energy"), fmt(bill.kwh * 1e3, 4) + " Wh"], [t("\u5E73\u5747\u529F\u7387", "Mean power"), fmt(bill.average, 2) + " W"]].map(([k, v]) => /* @__PURE__ */ import_react2.default.createElement("div", { key: k }, /* @__PURE__ */ import_react2.default.createElement("small", null, k), /* @__PURE__ */ import_react2.default.createElement("h3", null, v)))), /* @__PURE__ */ import_react2.default.createElement("p", null, t("\u5CF0\u503C\u529F\u7387", "Peak"), " ", fmt(bill.peak || null), " W\u3000\xB7\u3000", t("\u6309\u5F53\u524D\u7535\u4EF7\u548C\u5E73\u5747\u529F\u7387\u63A8\u7B97\u4E00\u5929", "Projected per day at the current rate"), " ", bill.daily == null ? "\u2014" : "\xA5 " + fmt(bill.daily, 3)), /* @__PURE__ */ import_react2.default.createElement("div", { className: "fields" }, /* @__PURE__ */ import_react2.default.createElement(NumberBox, { min: 0, max: 9999, step: 0.01, value: rate, onChange: setRate, label: t("\u7535\u4EF7 \xB7 \u5143/kWh", "Rate \xB7 CNY/kWh") }), /* @__PURE__ */ import_react2.default.createElement(NumberBox, { min: 0, max: 1e5, value: fixed, onChange: setFixed, label: t("\u672C\u76EE\u6807\u6574\u673A\u56FA\u5B9A\u529F\u7387 \xB7 W", "Fixed system power \xB7 W") })), /* @__PURE__ */ import_react2.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react2.default.createElement("p", { className: "fill" }, t("\u586B 0 \u6309\u677F\u5361\u5B9E\u6D4B\u79EF\u5206\uFF0C\u6B63\u6570\u6539\u4E3A\u6574\u673A\u4F30\u7B97\u3002\u65AD\u7EBF\u4E0D\u8865\u7B97\uFF0C\u8C03\u4EF7\u4EC5\u5F71\u54CD\u540E\u7EED\u533A\u95F4\u3002", "Zero uses GPU samples. Positive watts switch to system estimates. Only future intervals use new rates.")), /* @__PURE__ */ import_react2.default.createElement(Btn, { kind: "soft", disabled: !!busy, onClick: () => invoke("energy.update", { target: s.target, rate, fixed }, () => {
    setChannel(fixed ? "fixed" : "gpu");
    notify(t("\u8BA1\u8D39\u8BBE\u7F6E\u5DF2\u4FDD\u5B58", "Billing settings saved"));
  }) }, t("\u5E94\u7528\u8BBE\u7F6E", "Apply"))), live.ledger_error && /* @__PURE__ */ import_react2.default.createElement(Notice, { tone: "warning" }, t("\u7535\u8D39\u6570\u636E\u5E93\u5199\u5165\u5931\u8D25\uFF0C\u8BF7\u5148\u5BFC\u51FA\u3002", "Could not save the ledger. Export the bill first."))));
}
function Monitor() {
  const { live, s, t, busy, invoke, go, host } = useStudio();
  const [example, showExample] = (0, import_react2.useState)(null);
  const [interval, setInterval2] = (0, import_react2.useState)(s.interval), [record, setRecord] = (0, import_react2.useState)(false);
  const hw = live.hardware, rows = live.samples;
  const gpu = hw.gpus?.find((g) => g.index === (hw.gpu_index ?? 0));
  const active = live.monitor;
  const latest = s.records.find((r) => r.target === s.target && r.files.includes("telemetry.jsonl"));
  const [recent, setRecent] = (0, import_react2.useState)(null);
  const idle = !active && !rows.length;
  (0, import_react2.useEffect)(() => {
    let valid = true;
    if (idle && latest && latest.size < 2 * 1024 * 1024) rpc("history.open", { id: latest.id }).then((r) => {
      if (valid && r.points?.length) setRecent({ id: latest.id, points: r.points.slice(-120) });
    }).catch(() => {
    });
    return () => {
      valid = false;
    };
  }, [latest?.id, idle]);
  const past = idle && latest && recent?.id === latest.id ? recent.points : null;
  const subtitle = [hw.cpu, gpu?.name, hw.ram_gib ? fmt(hw.ram_gib) + " GiB RAM" : "", hw.source].filter(Boolean).join("\u3000\xB7\u3000");
  if (example && idle) return /* @__PURE__ */ import_react2.default.createElement(import_react2.default.Fragment, null, /* @__PURE__ */ import_react2.default.createElement(Heading, { title: t("\u76D1\u63A7\u793A\u4F8B", "Monitor demo"), sub: t("120 \u4E2A\u6A21\u62DF\u70B9\uFF0C\u672A\u8BFB\u53D6\u672C\u673A\u8BBE\u5907\uFF0C\u672A\u8FDE\u63A5\u670D\u52A1\u5668\uFF0C\u4E0D\u8BA1\u5165\u8D26\u5355\u3002", "120 synthetic samples. No hardware access, connections or charges.") }, /* @__PURE__ */ import_react2.default.createElement("span", { className: "pill amber" }, t("\u6A21\u62DF\u6570\u636E", "Synthetic")), /* @__PURE__ */ import_react2.default.createElement(Btn, { icon: "back", kind: "soft", onClick: () => showExample(null) }, t("\u8FD4\u56DE\u5B9E\u65F6\u76D1\u63A7", "Back to monitor"))), /* @__PURE__ */ import_react2.default.createElement(Dashboard, { points: example, hw: { ram_gib: 32, gpu_index: 0, gpus: [{ index: 0, total_gib: 16 }] } }));
  return /* @__PURE__ */ import_react2.default.createElement(import_react2.default.Fragment, null, /* @__PURE__ */ import_react2.default.createElement(Heading, { title: t("\u5B9E\u65F6\u76D1\u63A7", "Live monitor"), sub: subtitle || t("\u542F\u52A8\u540E\u8BFB\u53D6\u5F53\u524D\u76EE\u6807\u7684\u786C\u4EF6\u4F20\u611F\u5668\u3002\u76D1\u63A7\u4E0D\u4F1A\u5411\u6A21\u578B\u53D1\u9001\u8BF7\u6C42\u3002", "Start to read sensors on this target. Monitoring never sends model requests.") }, /* @__PURE__ */ import_react2.default.createElement("select", { "aria-label": t("\u91C7\u6837\u95F4\u9694", "Interval"), value: interval, disabled: active, onChange: (e) => setInterval2(+e.target.value) }, [1, 2, 5].map((v) => /* @__PURE__ */ import_react2.default.createElement("option", { value: v, key: v }, v, t(" \u79D2", " s")))), /* @__PURE__ */ import_react2.default.createElement(Checkbox, { value: record || !!live.recording, disabled: active, onChange: setRecord }, t("\u8BB0\u5F55\u5230\u5386\u53F2", "Record")), idle && /* @__PURE__ */ import_react2.default.createElement(Btn, { icon: "chart", onClick: () => showExample(sampleTrace()) }, t("\u67E5\u770B\u793A\u4F8B", "View demo")), /* @__PURE__ */ import_react2.default.createElement(Btn, { icon: "history", onClick: () => go("history") }, t("\u5386\u53F2", "History")), /* @__PURE__ */ import_react2.default.createElement(Btn, { icon: "download", disabled: !rows.length, onClick: () => exportSamples(rows) }, "CSV"), /* @__PURE__ */ import_react2.default.createElement(Btn, { icon: active ? "stop" : "play", kind: active ? "danger" : "primary", disabled: !!busy, onClick: () => {
    if (host.needsPassword) return go("servers");
    invoke(active ? "monitor.stop" : "monitor.start", { target: s.target, interval, record });
  } }, active ? t("\u6682\u505C\u76D1\u63A7", "Pause") : host.needsPassword ? t("\u5148\u89E3\u9501", "Unlock") : t("\u5F00\u59CB\u76D1\u63A7", "Start monitoring"))), live.error && /* @__PURE__ */ import_react2.default.createElement(Notice, { tone: "warning" }, live.error), /* @__PURE__ */ import_react2.default.createElement(Billing, null), past && /* @__PURE__ */ import_react2.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react2.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react2.default.createElement("span", { className: "pill amber" }, t("\u5386\u53F2\u9884\u89C8", "Saved data")), /* @__PURE__ */ import_react2.default.createElement("small", null, latest.name, "\u3000\xB7\u3000", timeLabel(past[0].at), " \u2013 ", clock(past.at(-1).at), "\u3000\xB7\u3000", t("\u672A\u8FDE\u63A5\u76EE\u6807", "Not connected"))), /* @__PURE__ */ import_react2.default.createElement(Btn, { kind: "small", icon: "history", onClick: () => go("history", { record: latest.id }) }, t("\u5B8C\u6574\u56DE\u653E", "Open playback"))), /* @__PURE__ */ import_react2.default.createElement(Dashboard, { points: past || rows.slice(-120), hw: past ? {} : hw, cores: past ? {} : live.cores }), /* @__PURE__ */ import_react2.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react2.default.createElement("small", null, past ? t("\u5386\u53F2\u6570\u636E\u4EC5\u4F9B\u56DE\u770B\uFF0C\u4E0D\u52A0\u5165\u672C\u6B21\u7535\u8D39\u3002", "Saved readings are not billed again.") : t("\u663E\u793A\u6700\u8FD1 120 \u4E2A\u70B9\uFF0CCSV \u4FDD\u7559\u6700\u8FD1 300 \u4E2A\u70B9\u3002\u7F3A\u5931\u8BFB\u6570\u663E\u793A\u4E3A\u6A2A\u7EBF\u3002", "Up to 120 points on charts and 300 in CSV. Missing readings show a dash."), "\u3000", clock(rows.at(-1)?.at)), rows.length > 0 && !active && /* @__PURE__ */ import_react2.default.createElement(Btn, { kind: "plain small", onClick: () => invoke("monitor.clear") }, t("\u6E05\u7A7A\u66F2\u7EBF", "Clear charts"))));
}

// src/tasks.jsx
var import_react3 = __toESM(require("react"), 1);
function useModes() {
  const { t } = useStudio();
  return {
    quick: [t("\u5FEB\u901F\u63A8\u7406 \xB7 2K / 4K", "Quick inference \xB7 2K / 4K"), t("\u4E24\u6863\u8F93\u5165\uFF0C\u6BCF\u6863 3 \u8F6E\uFF0C\u8F93\u51FA\u4E0A\u9650 128 token\u3002", "Two sizes, three runs each, up to 128 output tokens.")],
    full: [t("\u5B8C\u6574\u63A8\u7406 \xB7 \u81F3 32K", "Full inference \xB7 up to 32K"), t("\u77ED\u63D0\u793A 3 \u8F6E\uFF0C2K \u81F3 32K \u5171 5 \u6863\u3001\u6BCF\u6863 5 \u8F6E\u3002", "Three short runs plus five runs at each of five input lengths.")],
    custom: [t("\u81EA\u5B9A\u4E49\u63A8\u7406", "Custom inference"), t("\u6309\u8F93\u5165\u957F\u5EA6\u751F\u6210\u6587\u672C\uFF0C\u6216\u9010\u8F6E\u53D1\u9001\u540C\u4E00\u6BB5\u539F\u6587\u3002\u7ED3\u679C\u4E0D\u4FDD\u5B58\u63D0\u793A\u8BCD\u4E0E\u56DE\u590D\u6B63\u6587\u3002", "Generate by size or repeat the same prompt. Reports omit prompts and replies.")],
    scan: [t("\u8BBE\u5907\u6E05\u5355", "Device inventory"), t("\u8BFB\u53D6\u672C\u673A\u8BBE\u5907\u4FE1\u606F\u5E76\u751F\u6210\u62A5\u544A\uFF0C\u4E0D\u53D1\u9001\u63A8\u7406\u8BF7\u6C42\u3002", "Read local inventory and generate a report. No model requests.")],
    copy: [t("\u5355\u7EBF\u7A0B\u5185\u5B58\u590D\u5236", "Single-thread RAM copy"), t("\u5728\u672C\u673A\u590D\u5236 64 MiB \u7F13\u51B2\u533A\uFF0C\u7EA6\u5360\u7528 128 MiB \u5185\u5B58\u3002", "Copies 64 MiB locally using about 128 MiB of RAM.")],
    cpu: [t("\u7EAF CPU \u63A8\u7406 \xB7 GGUF", "CPU inference \xB7 GGUF"), t("Linux \u76EE\u6807\u9700\u8981 cpu082 \u76EE\u5F55\u4E0B\u7684\u5355\u4E2A GGUF\u3001llama-bench \u548C\u5DF2\u6838\u5BF9\u7684 CPU \u62D3\u6251\u3002", "Requires llama-bench, one GGUF in cpu082, and a verified CPU topology on Linux.")],
    memory: [t("\u591A\u7EBF\u7A0B\u5185\u5B58\u5E26\u5BBD", "Multi-thread memory bandwidth"), t("\u4F7F\u7528 Linux \u4E3B\u673A\u7684 CPU \u548C\u5185\u5B58\u5E26\u5BBD\uFF0C\u8FD0\u884C\u524D\u8BF7\u786E\u8BA4\u7A7A\u95F2\u3002", "Consumes CPU and memory bandwidth on a Linux host.")],
    tune: [t("Strata \u7EBF\u7A0B\u626B\u63CF", "Strata thread sweep"), t("\u4EC5\u9650\u660E\u786E\u5141\u8BB8\u91CD\u542F\u7684 Strata \u6863\u6848\u3002\u4EFB\u52A1\u4F1A\u91CD\u542F\u670D\u52A1\u3002", "Requires a Strata profile authorizing restarts. Restarts the service.")],
    experts: [t("Strata \u4E13\u5BB6\u8C03\u5EA6", "Strata expert placement"), t("\u5B9E\u9A8C\u529F\u80FD\uFF0C\u9700\u8981\u5339\u914D\u7684 CPU \u62D3\u6251\u3001\u670D\u52A1\u914D\u7F6E\u548C\u7EF4\u62A4\u7A97\u53E3\u3002\u4EFB\u52A1\u4F1A\u91CD\u542F\u670D\u52A1\u3002", "Experimental. Requires matching topology and a maintenance window. Restarts the service.")],
    compare: [t("\u591A\u673A\u5BF9\u6BD4", "Comparison"), t("\u5148\u6838\u5BF9\u76EE\u6807\u548C\u6A21\u578B\uFF0C\u518D\u6309\u76F8\u540C\u53C2\u6570\u5E76\u884C\u6D4B\u8BD5\u3002", "Verify models and targets before running the same workload in parallel.")],
    probe: [t("\u6838\u5BF9\u6A21\u578B", "Check models"), t("\u8FDE\u63A5\u9009\u4E2D\u76EE\u6807\u5E76\u8BFB\u53D6\u6A21\u578B ID \u6216\u6587\u4EF6\u54C8\u5E0C\uFF0C\u4E0D\u53D1\u9001\u63A8\u7406\u8BF7\u6C42\u3002", "Read model IDs or hashes from selected targets without inference.")]
  };
}
function JobPanel() {
  const { t, live, go, invoke, busy } = useStudio();
  const modes = useModes(), job = live.job;
  if (!job) return null;
  const labels = { running: t("\u8FD0\u884C\u4E2D", "Running"), done: t("\u5B8C\u6210", "Completed"), failed: t("\u5931\u8D25", "Failed"), partial: t("\u90E8\u5206\u5B8C\u6210", "Partial"), cancelled: t("\u5DF2\u53D6\u6D88", "Cancelled") };
  return /* @__PURE__ */ import_react3.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("h3", null, modes[job.mode][0], " \xB7 ", job.names.join(" / ")), /* @__PURE__ */ import_react3.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react3.default.createElement("span", { className: "pill " + (job.status === "failed" ? "amber" : "on") }, labels[job.status]), job.record && /* @__PURE__ */ import_react3.default.createElement(Btn, { onClick: () => go("history", { record: job.record }) }, t("\u6253\u5F00\u7ED3\u679C", "Open result")), job.status === "running" && ["probe", "compare"].includes(job.mode) && /* @__PURE__ */ import_react3.default.createElement(Btn, { disabled: !!busy, onClick: () => invoke("cancel") }, t("\u5F53\u524D\u6B65\u9AA4\u5B8C\u6210\u540E\u505C\u6B62", "Stop after step")))), /* @__PURE__ */ import_react3.default.createElement("pre", { className: "log" }, job.log.join("\n")), job.probe?.targets?.map((row) => /* @__PURE__ */ import_react3.default.createElement("small", { key: row.label }, row.label, " \xB7 ", row.hardware.cpu, " \xB7 ", row.hardware.gpu)));
}
function PlanSummary({ summary: p }) {
  const { t } = useStudio();
  const modes = useModes();
  return /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("b", null, modes[p.mode][0]), /* @__PURE__ */ import_react3.default.createElement("span", { className: "pill on" }, p.names.join(" / "))), p.protocol && /* @__PURE__ */ import_react3.default.createElement("p", null, p.protocol === "gguf" ? p.folder + " \xB7 " + p.threads + t(" \u7EBF\u7A0B", " threads") + " \xB7 PP" + p.input + " / TG" + p.output + " \xB7 CPU only" : "API \xB7 T " + p.temperature + " \xB7 seed " + p.seed + " \xB7 top_p 1 \xB7 " + p.output + " token"), p.ports && /* @__PURE__ */ import_react3.default.createElement("p", null, p.model || t("\u7531\u552F\u4E00\u53EF\u7528\u6A21\u578B\u786E\u5B9A", "Use the single available model"), p.protocol !== "gguf" && " \xB7 " + p.ports.map((v) => "127.0.0.1:" + v).join(" / ")), p.steps.length > 0 && /* @__PURE__ */ import_react3.default.createElement("div", { className: "table" }, /* @__PURE__ */ import_react3.default.createElement("table", null, /* @__PURE__ */ import_react3.default.createElement("thead", null, /* @__PURE__ */ import_react3.default.createElement("tr", null, /* @__PURE__ */ import_react3.default.createElement("th", null, t("\u8F93\u5165 token", "Input tokens")), /* @__PURE__ */ import_react3.default.createElement("th", null, t("\u8F93\u51FA\u4E0A\u9650", "Output cap")), /* @__PURE__ */ import_react3.default.createElement("th", null, t("\u6B63\u5F0F\u8F6E\u6B21", "Runs")))), /* @__PURE__ */ import_react3.default.createElement("tbody", null, p.steps.map(([input, output, n]) => /* @__PURE__ */ import_react3.default.createElement("tr", { key: input }, /* @__PURE__ */ import_react3.default.createElement("td", null, input || t(p.literal ? "\u81EA\u586B\u539F\u6587" : "\u77ED\u63D0\u793A", p.literal ? "Verbatim" : "Short")), /* @__PURE__ */ import_react3.default.createElement("td", null, output), /* @__PURE__ */ import_react3.default.createElement("td", null, n)))))), p.count > 0 && /* @__PURE__ */ import_react3.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react3.default.createElement("span", { className: "accent" }, t("\u5171 ", ""), p.count, t(" \u4E2A\u6B63\u5F0F\u6D4B\u91CF\u8F6E\u6B21", " measured runs")), /* @__PURE__ */ import_react3.default.createElement("small", null, p.warmup ? t("\u542B\u989D\u5916\u9884\u70ED", "Plus warm-up") : t("\u5173\u95ED\u9884\u70ED", "Warm-up off"), p.steps.length > 0 && !p.literal && t("\uFF0C\u6821\u51C6\u53E6\u8BA1", " and calibration excluded"))), p.restart && /* @__PURE__ */ import_react3.default.createElement(Notice, { tone: "warning" }, modes[p.mode][1]));
}
function Actions({ request, group = false }) {
  const { t, busy, invoke, jobActive, reviewing, host, go } = useStudio();
  const [dry, setDry] = (0, import_react3.useState)(null), [dialog, setDialog] = (0, import_react3.useState)(null), [name, setName] = (0, import_react3.useState)("");
  const modes = useModes();
  const disabled = !!busy || jobActive;
  const fingerprint = JSON.stringify(request);
  function review(actual, probe = false) {
    const plan = probe ? { ...request, mode: "probe" } : request;
    setDry(null);
    invoke(actual ? "prepare" : "preview", plan, (result) => {
      if (actual) {
        setName("");
        setDialog(result);
      } else setDry({ fingerprint, summary: result.summary });
    }, { sync: false });
  }
  function dismiss() {
    if (dialog?.ticket) invoke("dismiss", { ticket: dialog.ticket }, null, { sync: false });
    setDialog(null);
  }
  return /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("div", { className: "row" }, reviewing && /* @__PURE__ */ import_react3.default.createElement("small", { className: "gold" }, t("\u9884\u89C8\u4FDD\u62A4\u5DF2\u9501\u5B9A\u6267\u884C\uFF0C\u53EF\u79BB\u7EBF\u9884\u68C0\u3002", "Review mode permits offline checks only."))), /* @__PURE__ */ import_react3.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react3.default.createElement(Btn, { disabled, icon: "check", onClick: () => review(false) }, t("\u4EC5\u9884\u68C0", "Preview only")), group && /* @__PURE__ */ import_react3.default.createElement(Btn, { disabled: disabled || reviewing, onClick: () => review(true, true) }, t("\u6838\u5BF9\u6A21\u578B", "Check models")), /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: "primary", icon: "play", disabled: disabled || reviewing, onClick: () => review(true) }, group ? t("\u5F00\u59CB\u5BF9\u6BD4", "Start comparison") : t("\u5F00\u59CB\u6D4B\u8BD5", "Start test")))), dry?.fingerprint === fingerprint && /* @__PURE__ */ import_react3.default.createElement("section", { className: "panel" }, dry.summary.linuxOnly ? /* @__PURE__ */ import_react3.default.createElement(Notice, { tone: "warning" }, t("\u53C2\u6570\u6709\u6548\uFF0C\u4F46 Windows \u672C\u673A\u4E0D\u80FD\u6267\u884C GGUF \u591A\u673A\u5BF9\u6BD4\u3002\u8BF7\u9009\u62E9\u4E24\u53F0 Linux \u4E3B\u673A\u3002\u672A\u8FDE\u63A5\u76EE\u6807\u3002", "Parameters are valid. GGUF needs two Linux hosts. No connection was made.")) : /* @__PURE__ */ import_react3.default.createElement(Notice, { tone: "good" }, t("\u9884\u68C0\u901A\u8FC7\u3002\u672A\u8FDE\u63A5\u76EE\u6807\uFF0C\u672A\u53D1\u9001\u6A21\u578B\u8BF7\u6C42\u3002", "Preview passed. No connection or inference request was made.")), /* @__PURE__ */ import_react3.default.createElement(PlanSummary, { summary: dry.summary })), dialog && /* @__PURE__ */ import_react3.default.createElement(Modal, { title: t("\u786E\u8BA4\u672C\u6B21\u64CD\u4F5C", "Confirm action"), onClose: dismiss }, /* @__PURE__ */ import_react3.default.createElement(PlanSummary, { summary: dialog.summary }), dialog.summary.linuxOnly && /* @__PURE__ */ import_react3.default.createElement(Notice, { tone: "warning" }, t("\u8BF7\u4EC5\u9009\u62E9 Linux \u4E3B\u673A\u3002", "Select Linux hosts only.")), /* @__PURE__ */ import_react3.default.createElement(Notice, { tone: "warning" }, modes[dialog.summary.mode][1], dialog.summary.mode !== "probe" && t(" \u786E\u8BA4\u540E\u5C06\u5B9E\u9645\u6267\u884C\uFF0C\u8BF7\u6838\u5BF9\u76EE\u6807\u5E76\u907F\u5F00\u7E41\u5FD9\u65F6\u6BB5\u3002", " This runs real work. Check the target and availability.")), dialog.summary.restart && /* @__PURE__ */ import_react3.default.createElement(Field, { name: t("\u8F93\u5165\u4E3B\u673A\u540D\u786E\u8BA4\u91CD\u542F\u670D\u52A1", "Type the hostname to authorize service restarts") }, /* @__PURE__ */ import_react3.default.createElement("input", { value: name, onChange: (e) => setName(e.target.value), placeholder: dialog.summary.hostname })), /* @__PURE__ */ import_react3.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react3.default.createElement(Btn, { onClick: dismiss }, t("\u53D6\u6D88", "Cancel")), /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: "primary", disabled: !!busy || dialog.summary.linuxOnly || dialog.summary.restart && name !== dialog.summary.hostname, onClick: () => {
    const ticket = dialog.ticket;
    setDialog(null);
    setDry(null);
    invoke("execute", { ticket, confirm: true, host: name });
  } }, t("\u786E\u8BA4\u6267\u884C", "Confirm and run")))), /* @__PURE__ */ import_react3.default.createElement(JobPanel, null));
}
function Bench() {
  const { t, s, host, selection, go } = useStudio(), modes = useModes();
  const [mode, setMode] = (0, import_react3.useState)(selection.model ? "custom" : "quick");
  const [service, setService] = (0, import_react3.useState)({ port: selection.port ?? host.port ?? 8080, model: selection.model ?? host.model ?? "" });
  const [opts, setOpts] = (0, import_react3.useState)({ inputs: "2K, 4K, 8K", output: 512, repeats: 3, temperature: 0, warmup: true });
  const [prompt, setPrompt] = (0, import_react3.useState)(""), [literal, setLiteral] = (0, import_react3.useState)(false);
  const update = (key, value) => setOpts({ ...opts, [key]: value });
  const inference = ["quick", "full", "custom"].includes(mode);
  const settings = !inference ? {} : mode !== "custom" ? service : { ...service, ...opts };
  if (mode === "custom" && literal) {
    delete settings.inputs;
    settings.prompt = prompt;
  }
  const choices = ["quick", "custom", "full", ...s.target === "local" ? ["scan", "copy"] : ["cpu", "memory", ...s.strata ? ["tune", "experts"] : []]];
  return /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement(Heading, { title: t("\u6027\u80FD\u6D4B\u8BD5", "Benchmarks"), sub: t("\u9884\u68C0\u53EA\u68C0\u67E5\u8BA1\u5212\u3002\u5F00\u59CB\u6D4B\u8BD5\u540E\uFF0C\u6BCF\u6B21\u4EC5\u6267\u884C\u4E00\u4E2A\u4EFB\u52A1\u3002", "Preview checks the plan offline. One task runs at a time.") }, /* @__PURE__ */ import_react3.default.createElement(Btn, { icon: "history", onClick: () => go("history") }, t("\u5386\u53F2\u7ED3\u679C", "Results"))), /* @__PURE__ */ import_react3.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("h3", null, t("\u9009\u62E9\u4EFB\u52A1", "Task")), /* @__PURE__ */ import_react3.default.createElement("span", { className: "pill" }, host.name, " \xB7 ", s.target === "local" ? s.platform : "SSH / Linux")), /* @__PURE__ */ import_react3.default.createElement("div", { className: "seg" }, choices.map((k) => /* @__PURE__ */ import_react3.default.createElement(Btn, { key: k, kind: mode === k ? "active" : "", onClick: () => setMode(k) }, modes[k][0]))), /* @__PURE__ */ import_react3.default.createElement("p", null, modes[mode][1]), inference && /* @__PURE__ */ import_react3.default.createElement("div", { className: "grid" }, /* @__PURE__ */ import_react3.default.createElement(NumberBox, { value: service.port, onChange: (port) => setService({ ...service, port }), label: t("\u76EE\u6807\u56DE\u73AF\u7AEF\u53E3", "Target loopback port") }), /* @__PURE__ */ import_react3.default.createElement(Field, { name: t("\u6A21\u578B ID", "Model ID") }, /* @__PURE__ */ import_react3.default.createElement("input", { value: service.model, placeholder: t("\u53EA\u6709\u4E00\u4E2A\u6A21\u578B\u65F6\u53EF\u7559\u7A7A", "Optional for a single model"), onChange: (e) => setService({ ...service, model: e.target.value }) }))), mode === "custom" && /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement("hr", null), /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("h3", null, t("\u8F93\u5165\u4E0E\u751F\u6210\u53C2\u6570", "Workload")), /* @__PURE__ */ import_react3.default.createElement("div", { className: "seg" }, /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: !literal ? "active" : "", onClick: () => setLiteral(false) }, t("\u6309\u957F\u5EA6\u751F\u6210", "By size")), /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: literal ? "active" : "", onClick: () => setLiteral(true) }, t("\u81EA\u586B\u63D0\u793A\u8BCD", "My prompt")))), literal ? /* @__PURE__ */ import_react3.default.createElement(Field, { name: t("\u63D0\u793A\u8BCD \xB7 \u4EC5\u672C\u6B21\u4EFB\u52A1\u4F7F\u7528", "Prompt \xB7 this task only") }, /* @__PURE__ */ import_react3.default.createElement("textarea", { maxLength: 65536, value: prompt, onChange: (e) => setPrompt(e.target.value) })) : /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement(Field, { name: t("\u8F93\u5165\u957F\u5EA6 \xB7 1 \u81F3 8 \u6863\uFF0C1K = 1024 token", "Input sizes \xB7 1\u20138 levels, 1K = 1024 tokens") }, /* @__PURE__ */ import_react3.default.createElement("input", { value: opts.inputs, onChange: (e) => update("inputs", e.target.value) })), /* @__PURE__ */ import_react3.default.createElement("div", { className: "seg" }, ["512, 1K, 2K", "2K, 4K, 8K", "8K, 16K, 32K"].map((v) => /* @__PURE__ */ import_react3.default.createElement(Btn, { key: v, kind: "small " + (opts.inputs === v ? "active" : ""), onClick: () => update("inputs", v) }, v)))), /* @__PURE__ */ import_react3.default.createElement("div", { className: "fields" }, /* @__PURE__ */ import_react3.default.createElement(NumberBox, { value: opts.output, max: 32768, onChange: (v) => update("output", v), label: t("\u8F93\u51FA\u4E0A\u9650 \xB7 token", "Output cap \xB7 tokens") }), /* @__PURE__ */ import_react3.default.createElement(NumberBox, { value: opts.repeats, max: 20, onChange: (v) => update("repeats", v), label: t("\u6BCF\u6863\u6B21\u6570", "Repeats") }), /* @__PURE__ */ import_react3.default.createElement(NumberBox, { value: opts.temperature, min: 0, max: 2, step: 0.1, onChange: (v) => update("temperature", v), label: t("\u6E29\u5EA6", "Temperature") })), /* @__PURE__ */ import_react3.default.createElement(Checkbox, { value: opts.warmup, onChange: (v) => update("warmup", v) }, t("\u5148\u9884\u70ED\uFF0C\u4E0D\u8BA1\u5165\u6B63\u5F0F\u8F6E\u6B21", "Warm up before measurement"))), inference && /* @__PURE__ */ import_react3.default.createElement(Notice, null, t("\u76EE\u6807\u9700\u63D0\u4F9B\u517C\u5BB9\u7684\u6D41\u5F0F\u804A\u5929\u63A5\u53E3\u548C token \u8BA1\u6570\u3002\u957F\u63D0\u793A\u8BCD\u4F1A\u589E\u52A0\u6821\u51C6\u8BF7\u6C42\u3002", "Streaming chat and token counts are required. Long prompts add calibration requests."))), /* @__PURE__ */ import_react3.default.createElement(Actions, { request: { mode, target: s.target, settings } }));
}
function Compare() {
  const { s, t, hosts, go } = useStudio();
  const [ids, setIds] = (0, import_react3.useState)([s.target]), [native, setNative] = (0, import_react3.useState)(false), [named, setNamed] = (0, import_react3.useState)(false);
  const [values, setValues] = (0, import_react3.useState)({
    api: "",
    gguf: "",
    port: 0,
    temperature: 0,
    seed: 42,
    prompt: "",
    warmup: true,
    output: 128,
    repeats: 3,
    input: 512,
    threads: 6,
    folder: "cpu082"
  });
  const put = (key, val) => setValues({ ...values, [key]: val });
  const settings = native ? { mode: "gguf", model: values.gguf, input: values.input, threads: values.threads, folder: values.folder } : { mode: "api", model: values.api, port: values.port, temperature: values.temperature, seed: values.seed, prompt: values.prompt, warmup: values.warmup };
  Object.assign(settings, { output: values.output, repeats: values.repeats });
  function number(k, name, min, max, step = 1) {
    return /* @__PURE__ */ import_react3.default.createElement(NumberBox, { value: values[k], label: name, min, max, step, onChange: (v) => put(k, v) });
  }
  return /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement(Heading, { title: t("\u591A\u673A\u5BF9\u6BD4", "Compare targets"), sub: t("\u9009\u62E9 2\u20138 \u4E2A\u4E0D\u540C\u76EE\u6807\u3002\u6BCF\u8F6E\u4F7F\u7528\u540C\u4E00\u6A21\u578B\u4E0E\u53C2\u6570\uFF0C\u6309\u5B9E\u9645\u5DE5\u4F5C\u91CF\u51B3\u5B9A\u80FD\u5426\u6392\u540D\u3002", "Select 2\u20138 targets. Runs use matching parameters. Rankings require matching workloads.") }, /* @__PURE__ */ import_react3.default.createElement(Btn, { icon: "history", onClick: () => go("history", { category: "comparison" }) }, t("\u6253\u5F00\u8BB0\u5F55", "Open records"))), /* @__PURE__ */ import_react3.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("h3", null, t("\u5BF9\u6BD4\u76EE\u6807", "Targets"), " \xB7 ", ids.length, " / 8"), /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: "small", icon: "plus", onClick: () => go("servers") }, t("\u6DFB\u52A0\u670D\u52A1\u5668", "Add server"))), /* @__PURE__ */ import_react3.default.createElement("div", { className: "grid" }, hosts.map((h) => /* @__PURE__ */ import_react3.default.createElement("label", { key: h.id, className: "hostoption " + (ids.includes(h.id) ? "active" : "") }, /* @__PURE__ */ import_react3.default.createElement("input", { type: "checkbox", checked: ids.includes(h.id), disabled: h.invalid || !ids.includes(h.id) && ids.length >= 8, onChange: (e) => setIds(e.target.checked ? [...ids, h.id] : ids.filter((x) => x !== h.id)) }), /* @__PURE__ */ import_react3.default.createElement(Icon, { name: h.id === "local" ? "providers" : "servers", size: 21 }), /* @__PURE__ */ import_react3.default.createElement("div", { className: "fill" }, /* @__PURE__ */ import_react3.default.createElement("b", null, h.name), /* @__PURE__ */ import_react3.default.createElement("p", null, h.id === "local" ? s.platform : "SSH \xB7 Linux", " \xB7 ", t("\u7AEF\u53E3", "Port"), " ", h.port, h.needsPassword && t(" \xB7 \u8BF7\u5148\u89E3\u9501", " \xB7 Sign in first")))))), hosts.length < 2 && /* @__PURE__ */ import_react3.default.createElement("p", null, t("\u6DFB\u52A0 SSH \u670D\u52A1\u5668\u540E\u5373\u53EF\u9009\u62E9\u7B2C\u4E8C\u4E2A\u76EE\u6807\u3002", "Add a server to choose a second target.")), /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement(Checkbox, { value: named, onChange: setNamed }, t("\u5728\u5BFC\u51FA\u62A5\u544A\u4E2D\u4F7F\u7528\u670D\u52A1\u5668\u522B\u540D", "Include target names in exported reports")), !named && /* @__PURE__ */ import_react3.default.createElement("small", null, ids.map((id, i) => String.fromCharCode(65 + i) + " \xB7 " + hosts.find((h) => h.id === id)?.name).join("\u3000")))), /* @__PURE__ */ import_react3.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react3.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react3.default.createElement("h3", null, t("\u7EDF\u4E00\u6D4B\u8BD5\u53C2\u6570", "Shared settings")), /* @__PURE__ */ import_react3.default.createElement("div", { className: "seg" }, /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: !native ? "active" : "", onClick: () => setNative(false) }, "API"), /* @__PURE__ */ import_react3.default.createElement(Btn, { kind: native ? "active" : "", onClick: () => setNative(true) }, "GGUF \xB7 CPU"))), /* @__PURE__ */ import_react3.default.createElement("div", { className: "grid" }, /* @__PURE__ */ import_react3.default.createElement(Field, { name: native ? t("GGUF \u6587\u4EF6\u540D", "GGUF filename") : t("\u6A21\u578B ID", "Model ID") }, /* @__PURE__ */ import_react3.default.createElement(
    "input",
    {
      value: native ? values.gguf : values.api,
      onChange: (e) => put(native ? "gguf" : "api", e.target.value),
      placeholder: t("\u53EA\u6709\u4E00\u4E2A\u5339\u914D\u9879\u65F6\u53EF\u7559\u7A7A", "Optional with a single match")
    }
  )), native ? /* @__PURE__ */ import_react3.default.createElement(Field, { name: t("\u5DE5\u4F5C\u76EE\u5F55\u4E0B\u7684\u57FA\u51C6\u5B50\u76EE\u5F55", "Benchmark subfolder") }, /* @__PURE__ */ import_react3.default.createElement("input", { value: values.folder, onChange: (e) => put("folder", e.target.value) })) : number("port", t("\u7EDF\u4E00\u7AEF\u53E3 \xB7 0 \u6CBF\u7528\u5404\u81EA\u6863\u6848", "Shared port \xB7 0 uses each profile"), 0, 65535)), /* @__PURE__ */ import_react3.default.createElement("div", { className: "fields" }, native ? number("input", t("\u9884\u586B\u5145\u957F\u5EA6", "Prefill tokens"), 1, 8192) : number("temperature", t("\u6E29\u5EA6", "Temperature"), 0, 2, 0.1), native ? number("threads", t("CPU \u7EBF\u7A0B\u6570", "CPU threads"), 1, 1024) : number("seed", t("\u968F\u673A\u79CD\u5B50", "Seed"), 0, 2147483647), number("output", t("\u8F93\u51FA\u957F\u5EA6", "Output tokens"), 2, 8192), number("repeats", t("\u6B63\u5F0F\u8F6E\u6B21", "Measured runs"), 1, 20)), native ? /* @__PURE__ */ import_react3.default.createElement(Notice, { tone: ids.includes("local") && s.platform !== "Linux" ? "warning" : "" }, t("\u4EC5\u9650 Linux\u3002\u6BCF\u53F0\u9700\u51C6\u5907\u540C\u4E00 GGUF \u548C llama-bench\uFF0C\u6838\u5BF9\u4E24\u9879 SHA-256\u3002\u7981\u7528 GPU \u5378\u8F7D\uFF0Cbatch / ubatch \u56FA\u5B9A 512\u3002", "Linux only. Requires matching GGUF and llama-bench hashes. CPU only, batch and ubatch 512.")) : /* @__PURE__ */ import_react3.default.createElement(import_react3.default.Fragment, null, /* @__PURE__ */ import_react3.default.createElement(Checkbox, { value: values.warmup, onChange: (v) => put("warmup", v) }, t("\u6B63\u5F0F\u6D4B\u91CF\u524D\u9884\u70ED", "Warm up")), /* @__PURE__ */ import_react3.default.createElement("details", { className: "details" }, /* @__PURE__ */ import_react3.default.createElement("summary", null, t("\u81EA\u586B\u7EDF\u4E00\u63D0\u793A\u8BCD\uFF08\u53EF\u9009\uFF09", "Shared prompt (optional)")), /* @__PURE__ */ import_react3.default.createElement("textarea", { style: { width: "100%" }, placeholder: t("\u7A7A\u767D\u4F7F\u7528\u9ED8\u8BA4\u8F93\u5165", "Leave empty for generated input"), value: values.prompt, onChange: (e) => put("prompt", e.target.value) })), /* @__PURE__ */ import_react3.default.createElement("p", null, t("API \u53EA\u6838\u5BF9\u670D\u52A1\u516C\u5F00\u7684\u6A21\u578B ID\u3002\u76F8\u540C ID \u4ECD\u53EF\u80FD\u5BF9\u5E94\u4E0D\u540C\u6743\u91CD\u3002", "API checks use model IDs. Identical IDs may refer to different weights.")))), /* @__PURE__ */ import_react3.default.createElement(Actions, { request: { mode: "compare", targets: ids, settings, named }, group: true }));
}

// src/manage.jsx
var import_react6 = __toESM(require("react"), 1);

// src/servers.jsx
var import_react4 = __toESM(require("react"), 1);
var fresh = {
  name: "",
  host: "",
  user: "",
  sshPort: 22,
  hostname: "",
  work_dir: "InferFit",
  port: 8080,
  model: "",
  identities: "",
  cpu: "",
  gpu: "",
  physical_cores: "",
  logical_cpus: "",
  auth: "key",
  password: "",
  fingerprint: "",
  remember: false
};
function ServerForm({ initial, onClose }) {
  const { s, t, busy, run, refresh, notify } = useStudio();
  const [v, set] = (0, import_react4.useState)(initial), [error, setError] = (0, import_react4.useState)(""), [pin, setPin] = (0, import_react4.useState)("");
  const put = (k, val) => {
    set({ ...v, [k]: val });
    if (["host", "user", "sshPort", "auth"].includes(k)) {
      setPin("");
      set((prev) => ({ ...prev, fingerprint: "" }));
    }
  };
  const text = (k, name, placeholder = "", type = "text") => /* @__PURE__ */ import_react4.default.createElement(Field, { name }, /* @__PURE__ */ import_react4.default.createElement("input", { value: v[k] ?? "", placeholder, autoComplete: type === "password" ? "new-password" : "off", type, onChange: (e) => put(k, e.target.value) }));
  const number = (k, name, max = 65535) => /* @__PURE__ */ import_react4.default.createElement(NumberBox, { value: v[k], label: name, max, onChange: (val) => put(k, val) });
  const pw = v.auth === "password";
  function submit() {
    run(async () => {
      setError("");
      try {
        const args = v.profile ? { name: v.name, profile: v.profile, allowRestart: v.allowRestart } : {
          ...v,
          identities: v.identities.split("\n").map((x) => x.trim()).filter(Boolean)
        };
        await rpc(v.profile ? "server.import" : "server.save", args);
        await refresh();
        notify(t("\u5DF2\u4FDD\u5B58\u5230\u63D2\u4EF6\u5DE5\u4F5C\u533A", "Saved in the plugin workspace"));
        onClose();
      } catch (e) {
        if (e.fingerprint) {
          setPin(e.fingerprint);
          return;
        }
        setError(errorText(e.message, t));
      }
    });
  }
  return /* @__PURE__ */ import_react4.default.createElement(Modal, { title: v.profile ? t("\u5BFC\u5165\u670D\u52A1\u5668\u6863\u6848", "Import server") : v.id ? t("\u7F16\u8F91\u670D\u52A1\u5668", "Edit server") : t("\u6DFB\u52A0\u670D\u52A1\u5668", "Add server"), onClose }, error && /* @__PURE__ */ import_react4.default.createElement(Notice, { tone: "warning" }, error), text("name", t("\u663E\u793A\u540D\u79F0", "Display name"), t("\u4F8B\u5982\uFF1A\u5B9E\u9A8C\u673A", "e.g. Lab server")), v.profile ? /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, /* @__PURE__ */ import_react4.default.createElement(Notice, null, t("\u5BFC\u5165\u914D\u7F6E\u526F\u672C\uFF0C\u4E0D\u4FEE\u6539\u539F\u6863\u6848\uFF0C\u4E0D\u81EA\u52A8\u8FDE\u63A5\u3002\u8BF7\u52FF\u5BFC\u5165\u79C1\u94A5\u6587\u4EF6\u3002", "Saves a managed copy without connecting. Do not import private keys.")), s.strata && v.restartCapable && /* @__PURE__ */ import_react4.default.createElement(Checkbox, { value: v.allowRestart, onChange: (val) => put("allowRestart", val) }, t("\u4FDD\u7559\u6863\u6848\u4E2D\u7684 Strata \u91CD\u542F\u6743\u9650", "Retain authorized Strata restarts"))) : /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, /* @__PURE__ */ import_react4.default.createElement("div", { className: "seg" }, /* @__PURE__ */ import_react4.default.createElement(Btn, { kind: !pw ? "active" : "", onClick: () => put("auth", "key") }, t("SSH \u516C\u94A5", "SSH key")), /* @__PURE__ */ import_react4.default.createElement(Btn, { kind: pw ? "active" : "", onClick: () => put("auth", "password") }, t("\u8D26\u53F7\u5BC6\u7801", "Password"))), /* @__PURE__ */ import_react4.default.createElement("div", { className: "grid" }, text("host", t("\u4E3B\u673A\u5730\u5740", "Host"), t("IP \u6216\u57DF\u540D", "Address or domain")), number("sshPort", t("SSH \u7AEF\u53E3", "SSH port")), text("user", t("\u767B\u5F55\u7528\u6237", "Username")), pw ? text("password", t("\u767B\u5F55\u5BC6\u7801", "Password"), "", "password") : text("hostname", t("\u4E3B\u673A\u540D\u6821\u9A8C", "Expected hostname"), "hostname")), pw ? /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, !s.password && /* @__PURE__ */ import_react4.default.createElement(Notice, { tone: "warning" }, t("\u5F53\u524D Python \u672A\u5B89\u88C5 Paramiko\uFF0C\u8BF7\u7528\u516C\u94A5\u767B\u5F55\u3002", "Paramiko is unavailable. Use key authentication.")), pin && /* @__PURE__ */ import_react4.default.createElement(Notice, { tone: "warning" }, /* @__PURE__ */ import_react4.default.createElement("div", { className: "stack" }, /* @__PURE__ */ import_react4.default.createElement("span", null, t("\u9996\u6B21\u8FDE\u63A5\u3002\u8BF7\u901A\u8FC7\u53EF\u4FE1\u6E20\u9053\u6838\u5BF9\u4E3B\u673A\u6307\u7EB9\uFF0C\u6838\u5BF9\u524D\u4E0D\u53D1\u9001\u5BC6\u7801\u3002", "Verify the first host key through a trusted channel before sign-in.")), /* @__PURE__ */ import_react4.default.createElement("code", null, pin), /* @__PURE__ */ import_react4.default.createElement(Checkbox, { value: v.fingerprint === pin, onChange: (ok) => put("fingerprint", ok ? pin : "") }, t("\u6211\u5DF2\u6838\u5BF9\u6307\u7EB9", "I verified this fingerprint")))), s.platform === "Windows" && /* @__PURE__ */ import_react4.default.createElement(Checkbox, { value: v.remember, onChange: (val) => put("remember", val) }, t("\u4F7F\u7528 Windows DPAPI \u52A0\u5BC6\u4FDD\u5B58\u5BC6\u7801", "Remember with Windows DPAPI"))) : /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, /* @__PURE__ */ import_react4.default.createElement(
    Field,
    {
      name: t("\u8EAB\u4EFD\u6587\u4EF6\u8DEF\u5F84 \xB7 \u53EF\u9009\uFF0C\u6BCF\u884C\u4E00\u4E2A", "Identity file paths \xB7 one per line, optional"),
      hint: t("\u53EA\u586B\u5199\u8DEF\u5F84\u3002\u4F7F\u7528 OpenSSH \u5DF2\u4FE1\u4EFB\u7684\u4E3B\u673A\u5BC6\u94A5\uFF0C\u4FDD\u5B58\u65F6\u4E0D\u8FDE\u63A5\u3002", "Paths only. OpenSSH must already trust the host. Saving is offline.")
    },
    /* @__PURE__ */ import_react4.default.createElement("textarea", { rows: "2", value: v.identities, onChange: (e) => put("identities", e.target.value), placeholder: "~/.ssh/id_ed25519" })
  )), /* @__PURE__ */ import_react4.default.createElement("div", { className: "grid" }, number("port", t("\u6A21\u578B\u7AEF\u53E3", "Model port")), text("model", "Model ID")), /* @__PURE__ */ import_react4.default.createElement("details", { className: "details" }, /* @__PURE__ */ import_react4.default.createElement("summary", null, t("\u786C\u4EF6\u6821\u9A8C\u4E0E\u8FDC\u7AEF\u5DE5\u4F5C\u76EE\u5F55", "Hardware checks and remote folder")), /* @__PURE__ */ import_react4.default.createElement("div", { className: "grid" }, text("work_dir", t("\u7528\u6237\u76EE\u5F55\u4E0B\u7684\u5DE5\u4F5C\u6587\u4EF6\u5939", "Working folder in home")), text("gpu", t("GPU \u578B\u53F7", "GPU model")), !pw && /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, text("cpu", t("CPU \u578B\u53F7", "CPU model")), number("physical_cores", t("\u7269\u7406\u6838\u5FC3", "Physical cores")), number("logical_cpus", t("\u903B\u8F91\u5904\u7406\u5668", "Logical CPUs"))))), v.id && /* @__PURE__ */ import_react4.default.createElement("small", null, t("\u7F16\u8F91\u4FDD\u5B58\u540E\u4E0D\u7EE7\u627F\u539F\u91CD\u542F\u6388\u6743\u3002", "Editing clears restart authorization."))), /* @__PURE__ */ import_react4.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react4.default.createElement(Btn, { onClick: onClose }, t("\u53D6\u6D88", "Cancel")), /* @__PURE__ */ import_react4.default.createElement(Btn, { kind: "primary", disabled: !!busy || !v.name.trim() || !v.profile && pw && (!s.password || !v.password || !!pin && v.fingerprint !== pin), onClick: submit }, v.profile ? t("\u5BFC\u5165", "Import") : pw ? t("\u767B\u5F55\u5E76\u4FDD\u5B58", "Sign in and save") : t("\u4FDD\u5B58", "Save"))));
}
function Servers() {
  const { s, t, live, run, busy, jobActive, invoke, notify, go } = useStudio();
  const [editor, setEditor] = (0, import_react4.useState)(null), [dialog, setDialog] = (0, import_react4.useState)(null), [password, setPassword] = (0, import_react4.useState)(""), [addresses, setAddresses] = (0, import_react4.useState)(null);
  const locked = jobActive || live.monitor || !!busy;
  const upload = (f) => run(async () => {
    if (f.size > 65536) throw Error(t("\u6863\u6848\u4E0D\u80FD\u8D85\u8FC7 64 KiB", "Profile must be under 64 KiB"));
    const profile = await f.text();
    const obj = JSON.parse(profile);
    if (!obj.target || !obj.ssh) throw Error(t("\u8BF7\u9009\u62E9 InferFit \u7684\u670D\u52A1\u5668\u6863\u6848", "Select an InferFit profile"));
    setEditor({ name: obj.target.hostname || "", profile, restartCapable: obj.target.allow_restart === true });
  });
  function edit(h) {
    invoke("server.edit", { id: h.id }, ({ ssh, target }) => {
      setEditor({
        ...fresh,
        ...target,
        id: h.id,
        name: h.name,
        host: ssh.host,
        user: ssh.user,
        sshPort: ssh.port ?? 22,
        identities: (ssh.identities || []).join("\n"),
        auth: ssh.auth || "key",
        fingerprint: ssh.fingerprint || ""
      });
    }, { sync: false });
  }
  function finish() {
    setDialog(null);
    setPassword("");
  }
  return /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, /* @__PURE__ */ import_react4.default.createElement(Heading, { title: t("\u670D\u52A1\u5668", "Servers"), sub: t("\u53EA\u7BA1\u7406\u5F53\u524D\u63D2\u4EF6\u5DE5\u4F5C\u533A\u7684\u6863\u6848\u3002\u5207\u6362\u76EE\u6807\u4F1A\u505C\u6B62\u91C7\u6837\uFF0C\u4E0D\u81EA\u52A8\u53D1\u8D77 SSH \u8FDE\u63A5\u3002", "Profiles belong to this workspace. Switching stops monitoring without connecting.") }, /* @__PURE__ */ import_react4.default.createElement(Picker, { accept: ".json", onPick: upload }, t("\u5BFC\u5165\u6863\u6848", "Import")), /* @__PURE__ */ import_react4.default.createElement(Btn, { icon: "plus", disabled: locked, kind: "primary", onClick: () => setEditor(fresh) }, t("\u6DFB\u52A0\u670D\u52A1\u5668", "Add server"))), /* @__PURE__ */ import_react4.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react4.default.createElement("small", null, "Python ", s.python, "\u3000\xB7\u3000OpenSSH ", s.openssh ? "\u2713" : "\u2014", "\u3000\xB7\u3000Paramiko ", s.password ? "\u2713" : "\u2014"), /* @__PURE__ */ import_react4.default.createElement(Checkbox, { value: !!addresses, onChange: (v) => v ? invoke("server.addresses", {}, setAddresses, { sync: false }) : setAddresses(null) }, t("\u663E\u793A\u8FDE\u63A5\u5730\u5740", "Show destinations"))), locked && !busy && /* @__PURE__ */ import_react4.default.createElement(Notice, null, t("\u8FD0\u884C\u4E2D\uFF0C\u6682\u505C\u76D1\u63A7\u6216\u7B49\u5F85\u4EFB\u52A1\u7ED3\u675F\u540E\u518D\u7F16\u8F91\u6863\u6848\u3002", "Pause monitoring or wait for the task to finish before editing.")), !s.servers.length && /* @__PURE__ */ import_react4.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react4.default.createElement(Empty, { icon: "servers", title: t("\u5C1A\u672A\u6DFB\u52A0 SSH \u670D\u52A1\u5668", "No SSH servers yet"), desc: t("\u53EF\u5BFC\u5165 InferFit \u6863\u6848\u6216\u6DFB\u52A0 Linux \u4E3B\u673A\u3002\u672C\u673A\u5DF2\u5728\u9876\u90E8\u76EE\u6807\u9009\u62E9\u5668\u4E2D\u3002", "Import an InferFit profile or add a Linux host. Local is available above.") })), s.servers.map((h) => /* @__PURE__ */ import_react4.default.createElement("section", { className: "panel", key: h.id }, /* @__PURE__ */ import_react4.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react4.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react4.default.createElement(Icon, { name: "servers", size: 22 }), /* @__PURE__ */ import_react4.default.createElement("h3", null, h.name), h.id === s.target && /* @__PURE__ */ import_react4.default.createElement("span", { className: "pill on" }, t("\u5F53\u524D\u76EE\u6807", "Selected")), /* @__PURE__ */ import_react4.default.createElement("span", { className: "pill" }, h.auth === "password" ? t("\u5BC6\u7801", "Password") : t("SSH \u516C\u94A5", "SSH key"))), /* @__PURE__ */ import_react4.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react4.default.createElement(Btn, { kind: "small", icon: "edit", disabled: locked || h.invalid, onClick: () => edit(h) }, t("\u7F16\u8F91", "Edit")), /* @__PURE__ */ import_react4.default.createElement(Btn, { kind: "small danger", disabled: locked, onClick: () => setDialog({ h, remove: true }) }, t("\u79FB\u9664", "Remove")))), h.invalid ? /* @__PURE__ */ import_react4.default.createElement(Notice, { tone: "warning" }, t("\u6863\u6848\u5DF2\u5931\u6548\uFF0C\u8BF7\u91CD\u65B0\u5BFC\u5165\u3002", "Profile invalid. Re-import it.")) : /* @__PURE__ */ import_react4.default.createElement(import_react4.default.Fragment, null, /* @__PURE__ */ import_react4.default.createElement("div", { className: "grid3" }, /* @__PURE__ */ import_react4.default.createElement("div", null, /* @__PURE__ */ import_react4.default.createElement("small", null, t("\u8FDE\u63A5", "Connection")), /* @__PURE__ */ import_react4.default.createElement("div", null, addresses?.[h.id] ? addresses[h.id] + ":" + h.sshPort : "SSH \xB7 Linux")), /* @__PURE__ */ import_react4.default.createElement("div", null, /* @__PURE__ */ import_react4.default.createElement("small", null, t("\u76EE\u6807\u670D\u52A1", "Model endpoint")), /* @__PURE__ */ import_react4.default.createElement("div", null, "127.0.0.1:", h.port)), /* @__PURE__ */ import_react4.default.createElement("div", null, /* @__PURE__ */ import_react4.default.createElement("small", null, t("\u6821\u9A8C\u72B6\u6001", "Identity")), /* @__PURE__ */ import_react4.default.createElement("div", null, h.verified ? t("\u5DF2\u9A8C\u8BC1", "Verified") : h.needsPassword ? t("\u4F1A\u8BDD\u5F85\u89E3\u9501", "Locked") : t("\u672C\u6B21\u5C1A\u672A\u9A8C\u8BC1", "Not checked yet")))), /* @__PURE__ */ import_react4.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react4.default.createElement(Btn, { disabled: !!busy, onClick: () => invoke("server.check", { id: h.id }, () => notify(t("\u6863\u6848\u9884\u68C0\u901A\u8FC7\uFF0C\u672A\u8FDE\u63A5", "Profile valid. No connection made.")), { sync: false }) }, t("\u9884\u68C0", "Check profile")), /* @__PURE__ */ import_react4.default.createElement(Btn, { disabled: !!busy, onClick: () => h.needsPassword ? setDialog({ h }) : invoke("server.verify", { id: h.id }, () => notify(t("\u8EAB\u4EFD\u9A8C\u8BC1\u6210\u529F", "Verified")), { label: t("\u6B63\u5728\u9A8C\u8BC1 SSH \u8EAB\u4EFD\u2026", "Verifying SSH identity\u2026") }) }, h.needsPassword ? t("\u89E3\u9501\u4F1A\u8BDD", "Unlock") : t("\u6D4B\u8BD5\u8FDE\u63A5", "Verify SSH")), /* @__PURE__ */ import_react4.default.createElement(Btn, { disabled: jobActive || !!busy, kind: "soft", icon: "monitor", onClick: () => invoke("select", { target: h.id }, () => go("monitor")) }, t("\u8FDB\u5165\u76D1\u63A7", "Open monitor")))))), editor && /* @__PURE__ */ import_react4.default.createElement(ServerForm, { initial: editor, onClose: () => {
    setEditor(null);
    setAddresses(null);
  } }), dialog && /* @__PURE__ */ import_react4.default.createElement(Modal, { title: dialog.h.name, onClose: finish }, dialog.remove ? /* @__PURE__ */ import_react4.default.createElement("p", null, t("\u4EC5\u4ECE\u6B64\u5DE5\u4F5C\u533A\u89E3\u9664\u5173\u8054\uFF0C\u4FDD\u7559\u6863\u6848\u548C\u7ED3\u679C\u6587\u4EF6\u3002", "Unlink from this workspace. Existing files are kept.")) : /* @__PURE__ */ import_react4.default.createElement(Field, { name: t("SSH \u5BC6\u7801 \xB7 \u4EC5\u672C\u6B21\u4F1A\u8BDD", "SSH password \xB7 this session only") }, /* @__PURE__ */ import_react4.default.createElement("input", { type: "password", autoComplete: "new-password", value: password, onChange: (e) => setPassword(e.target.value) })), /* @__PURE__ */ import_react4.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react4.default.createElement(Btn, { onClick: finish }, t("\u53D6\u6D88", "Cancel")), /* @__PURE__ */ import_react4.default.createElement(Btn, { disabled: !!busy, kind: dialog.remove ? "danger" : "primary", onClick: () => {
    invoke(dialog.remove ? "server.remove" : "server.unlock", { id: dialog.h.id, password });
    finish();
  } }, dialog.remove ? t("\u786E\u8BA4\u79FB\u9664", "Unlink") : t("\u767B\u5F55", "Sign in")))));
}

// src/models.jsx
var import_react5 = __toESM(require("react"), 1);
function Budget({ file, onClose }) {
  const { t, live, invoke, busy } = useStudio();
  const hw = live.hardware, gpu = hw.gpus?.find((g) => g.index === (hw.gpu_index ?? 0));
  const [cfg, set] = (0, import_react5.useState)({
    file: file?.path || "",
    weights: file?.bytes ? Math.round(file.bytes / 1024 ** 3 * 1e3) / 1e3 : "",
    ram: hw.ram_gib ? Math.round(hw.ram_gib) : "",
    vram: gpu?.total_gib ? Math.round(gpu.total_gib) : "",
    kv: 1,
    reserve: 1,
    context: 4096,
    auto: file?.kind === "GGUF" && file?.files === 1
  });
  const [answer, setAnswer] = (0, import_react5.useState)(null);
  const change = (k, v) => {
    set({ ...cfg, [k]: v });
    setAnswer(null);
  };
  const n = (k, label) => /* @__PURE__ */ import_react5.default.createElement(NumberBox, { key: k, min: k === "context" ? 1 : 0, step: k === "context" ? 1 : 0.1, max: k === "context" ? 1048576 : 1e6, value: cfg[k], label, onChange: (v) => change(k, v) });
  const result = {
    gpu_candidate: t("\u663E\u5B58\u53EF\u5BB9\u7EB3\u6743\u91CD", "GPU candidate"),
    hybrid_candidate: t("\u9700\u8981\u90E8\u5206\u6743\u91CD\u9A7B\u7559\u7CFB\u7EDF\u5185\u5B58", "Hybrid GPU / RAM candidate"),
    over_budget: t("\u8D85\u51FA\u5185\u5B58\u4E0E\u663E\u5B58\u9884\u7B97", "Over budget"),
    gpu_reserve_exceeds_budget: t("KV \u548C\u9884\u7559\u7A7A\u95F4\u5DF2\u8D85\u51FA\u663E\u5B58", "KV and reserve exceed VRAM")
  };
  return /* @__PURE__ */ import_react5.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react5.default.createElement("h3", null, t("\u5BB9\u91CF\u89C4\u5212", "Capacity planner"), file ? " \xB7 " + file.name : ""), /* @__PURE__ */ import_react5.default.createElement(Btn, { icon: "x", "aria-label": t("\u5173\u95ED\u5BB9\u91CF\u89C4\u5212", "Close planner"), onClick: onClose })), /* @__PURE__ */ import_react5.default.createElement("p", null, t("\u5404\u9879\u5BB9\u91CF\u4EE5 GiB \u8BA1\u3002\u586B\u5199\u53EF\u7528\u5185\u5B58\u548C\u663E\u5B58\u9884\u7B97\uFF0C\u6743\u91CD\u4F18\u5148\u653E\u5728\u663E\u5B58\u4E2D\uFF0C\u4F30\u7B97\u4E0D\u5305\u542B\u8FD0\u884C\u65F6\u4E34\u65F6\u7F13\u51B2\u533A\u3002", "Use available RAM and VRAM budgets in GiB. Prioritizes GPU weights and excludes runtime scratch space.")), file?.kind === "GGUF" && file.files === 1 && /* @__PURE__ */ import_react5.default.createElement(Checkbox, { value: cfg.auto, onChange: (v) => change("auto", v) }, t("\u4ECE GGUF \u5143\u6570\u636E\u4F30\u7B97 FP16 KV \u7F13\u5B58", "Estimate FP16 KV from GGUF metadata")), /* @__PURE__ */ import_react5.default.createElement("div", { className: "fields" }, file ? /* @__PURE__ */ import_react5.default.createElement(Field, { name: t("\u6743\u91CD\u5927\u5C0F", "Weights") }, /* @__PURE__ */ import_react5.default.createElement("input", { value: cfg.weights, readOnly: true })) : n("weights", t("\u6743\u91CD\u5927\u5C0F", "Weights")), n("ram", t("\u7CFB\u7EDF\u5185\u5B58\u9884\u7B97", "RAM budget")), n("vram", t("\u663E\u5B58\u9884\u7B97", "VRAM budget")), n("reserve", t("\u663E\u5B58\u9884\u7559", "VRAM reserve")), cfg.auto ? n("context", t("\u4E0A\u4E0B\u6587\u957F\u5EA6 \xB7 token", "Context \xB7 tokens")) : n("kv", t("KV \u7F13\u5B58", "KV cache"))), /* @__PURE__ */ import_react5.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react5.default.createElement(Btn, { disabled: !!busy, kind: "primary", onClick: () => invoke("models.capacity", cfg, setAnswer, { sync: false }) }, t("\u8BA1\u7B97\u5BB9\u91CF", "Estimate"))), answer && /* @__PURE__ */ import_react5.default.createElement(import_react5.default.Fragment, null, /* @__PURE__ */ import_react5.default.createElement(Notice, { tone: answer.status.includes("candidate") ? "good" : "warning" }, result[answer.status]), /* @__PURE__ */ import_react5.default.createElement("div", { className: "grid3" }, /* @__PURE__ */ import_react5.default.createElement("div", null, /* @__PURE__ */ import_react5.default.createElement("small", null, t("\u663E\u5B58\u53EF\u653E\u6743\u91CD", "VRAM for weights")), /* @__PURE__ */ import_react5.default.createElement("h3", null, fmt(answer.gpu_weight_budget_gib, 2), " GiB")), /* @__PURE__ */ import_react5.default.createElement("div", null, /* @__PURE__ */ import_react5.default.createElement("small", null, t("\u6700\u5C11\u4E3B\u5B58\u6743\u91CD", "Minimum RAM weights")), /* @__PURE__ */ import_react5.default.createElement("h3", null, fmt(answer.min_host_weights_gib, 2), " GiB")), /* @__PURE__ */ import_react5.default.createElement("div", null, /* @__PURE__ */ import_react5.default.createElement("small", null, t("KV \u7F13\u5B58", "KV cache")), /* @__PURE__ */ import_react5.default.createElement("h3", null, fmt(answer.kv_gib, 3), " GiB"))), answer.meta && /* @__PURE__ */ import_react5.default.createElement("p", null, answer.meta.architecture, " \xB7 ", answer.meta.blocks, " ", t("\u5C42", "layers"), " \xB7 ", bytes(answer.meta.kv_bytes_per_token), "/token", answer.meta.trained_context && cfg.context > answer.meta.trained_context && t("\u5DF2\u8D85\u8FC7\u8BAD\u7EC3\u4E0A\u4E0B\u6587\u3002", "Beyond trained context."))));
}
function Models() {
  const { t, s, go, catalog: c, busy, invoke, jobActive } = useStudio();
  const [mode, setMode] = (0, import_react5.useState)("all"), [port, setPort] = (0, import_react5.useState)(8080), [path, setPath] = (0, import_react5.useState)(""), [search, setSearch] = (0, import_react5.useState)("");
  const [budget, setBudget] = (0, import_react5.useState)(null), [limit, more] = (0, import_react5.useState)(40), [paths, setPaths] = (0, import_react5.useState)(false);
  const hits = (c.files || []).filter((f) => f.name.toLowerCase().includes(search.toLowerCase()));
  const [serviceSearch, filterServices] = (0, import_react5.useState)("");
  const edit = (folders) => invoke("models.paths", { folders }, () => setPath(""));
  const test = (service, model) => {
    const next = () => go("test", { model, port: Number(new URL(service.url).port) || 80 });
    if (s.target === "local") next();
    else invoke("select", { target: "local" }, next);
  };
  function planner(file) {
    setBudget(file || {});
    document.querySelector(".ifs .stage")?.scrollTo(0, 0);
  }
  return /* @__PURE__ */ import_react5.default.createElement(import_react5.default.Fragment, null, /* @__PURE__ */ import_react5.default.createElement(Heading, { title: t("\u6A21\u578B\u5E93", "Model library"), sub: t("\u626B\u63CF\u5728 DSH \u6240\u5728\u7535\u8111\u6267\u884C\uFF0C\u72EC\u7ACB\u4E8E\u5DF2\u9009 SSH \u76EE\u6807\u3002\u53EA\u67E5\u6587\u4EF6\u5143\u6570\u636E\u548C\u670D\u52A1\u6A21\u578B\u5217\u8868\uFF0C\u4E0D\u52A0\u8F7D\u6743\u91CD\u3002", "Scan the DSH host regardless of SSH selection. Reads file metadata and model lists without loading weights.") }, /* @__PURE__ */ import_react5.default.createElement(Btn, { icon: "chart", onClick: () => planner(null) }, t("\u5BB9\u91CF\u89C4\u5212", "Capacity")), /* @__PURE__ */ import_react5.default.createElement(Btn, { icon: "models", disabled: !!busy, kind: "primary", onClick: () => invoke("models.scan", { mode, port }, () => more(40), { label: t("\u6B63\u5728\u8BFB\u53D6\u6A21\u578B\u76EE\u5F55\u2026", "Reading catalog\u2026") }) }, t("\u626B\u63CF\u672C\u673A", "Scan host"))), budget && /* @__PURE__ */ import_react5.default.createElement(Budget, { key: budget?.path || "manual", file: budget.path ? budget : null, onClose: () => setBudget(null) }), /* @__PURE__ */ import_react5.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "seg" }, [["all", "\u670D\u52A1\u4E0E\u6587\u4EF6", "Both"], ["services", "\u4EC5\u670D\u52A1", "Services"], ["files", "\u4EC5\u6587\u4EF6", "Files"]].map(([k, cn, en]) => /* @__PURE__ */ import_react5.default.createElement(Btn, { kind: mode === k ? "active" : "", key: k, onClick: () => setMode(k) }, t(cn, en)))), mode !== "files" && /* @__PURE__ */ import_react5.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react5.default.createElement("small", null, t("\u9644\u52A0\u7AEF\u53E3", "Extra port")), /* @__PURE__ */ import_react5.default.createElement("input", { "aria-label": "Port", style: { width: 96 }, type: "number", value: port, onChange: (e) => setPort(Number(e.target.value)) }))), mode !== "files" && /* @__PURE__ */ import_react5.default.createElement("small", null, "Ollama \xB7 11434\u3000/\u3000LM Studio \xB7 1234\u3000/\u3000OpenAI compatible \xB7 8080"), mode !== "services" && /* @__PURE__ */ import_react5.default.createElement("details", { className: "details" }, /* @__PURE__ */ import_react5.default.createElement("summary", null, t("\u626B\u63CF\u76EE\u5F55", "Search folders"), " \xB7 ", t("\u9ED8\u8BA4\u6A21\u578B\u76EE\u5F55 + ", "Defaults + "), s.folders.length), /* @__PURE__ */ import_react5.default.createElement("div", { className: "stack" }, /* @__PURE__ */ import_react5.default.createElement("small", null, t("\u5305\u542B LM Studio\u3001Ollama\u3001Hugging Face \u7F13\u5B58\u4E0E\u7528\u6237 models \u76EE\u5F55\u3002\u989D\u5916\u8DEF\u5F84\u9700\u5728 DSH \u4E3B\u673A\u4E0A\u53EF\u8BBF\u95EE\u3002", "Includes LM Studio, Ollama, Hugging Face caches and ~/models. Extra paths refer to the DSH host.")), s.folders.map((f) => /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar", key: f }, /* @__PURE__ */ import_react5.default.createElement("span", null, f), /* @__PURE__ */ import_react5.default.createElement(Btn, { kind: "small", onClick: () => edit(s.folders.filter((p) => p !== f)) }, t("\u79FB\u9664\u76EE\u5F55", "Forget")))), /* @__PURE__ */ import_react5.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react5.default.createElement("input", { className: "fill", placeholder: t("\u6DFB\u52A0\u6A21\u578B\u76EE\u5F55\u7684\u5B8C\u6574\u8DEF\u5F84", "Absolute path to model folder"), value: path, onChange: (e) => setPath(e.target.value) }), /* @__PURE__ */ import_react5.default.createElement(Btn, { disabled: !path || !!busy, onClick: () => edit([...s.folders, path]) }, t("\u6DFB\u52A0\u76EE\u5F55", "Add folder")))))), !c.files ? /* @__PURE__ */ import_react5.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react5.default.createElement(Empty, { icon: "models", title: t("\u5C1A\u672A\u8BFB\u53D6\u6A21\u578B\u5E93", "Catalog is idle"), desc: t("\u670D\u52A1\u6A21\u578B\u53EF\u76F4\u63A5\u5E26\u5165\u6D4B\u8BD5\u3002\u78C1\u76D8\u4E0A\u7684\u5355\u6587\u4EF6 GGUF \u53EF\u7528\u6765\u4F30\u7B97\u4E0A\u4E0B\u6587\u5BB9\u91CF\u3002", "Select a service model for a test, or estimate memory for an on-disk GGUF.") })) : /* @__PURE__ */ import_react5.default.createElement(import_react5.default.Fragment, null, c.services?.length > 0 && /* @__PURE__ */ import_react5.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react5.default.createElement("h3", null, t("\u672C\u673A\u6A21\u578B\u670D\u52A1", "Local endpoints")), /* @__PURE__ */ import_react5.default.createElement("input", { value: serviceSearch, placeholder: t("\u7B5B\u9009\u6A21\u578B ID", "Filter model IDs"), onChange: (e) => filterServices(e.target.value) })), c.services.map((service, i) => /* @__PURE__ */ import_react5.default.createElement("div", { key: i, className: "stack" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react5.default.createElement(Icon, { name: "api" }), /* @__PURE__ */ import_react5.default.createElement("b", null, service.name), /* @__PURE__ */ import_react5.default.createElement("small", null, service.url)), /* @__PURE__ */ import_react5.default.createElement("span", { className: "pill " + (service.status === "ok" ? "on" : "") }, service.status === "ok" ? service.models.length + t(" \u4E2A\u6A21\u578B", " models") : t("\u672A\u83B7\u53D6\u5217\u8868", "Unavailable"))), service.models.filter((m) => m.toLowerCase().includes(serviceSearch.toLowerCase())).map((m) => /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar", key: m }, /* @__PURE__ */ import_react5.default.createElement("span", { className: "fill" }, m), /* @__PURE__ */ import_react5.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react5.default.createElement(Btn, { kind: "small", onClick: () => go("providers", { service: { ...service, models: [m] } }) }, t("\u6DFB\u52A0\u5230\u63D0\u4F9B\u5546", "Add provider")), /* @__PURE__ */ import_react5.default.createElement(Btn, { kind: "small soft", disabled: jobActive || !!busy, onClick: () => test(service, m) }, t("\u7528\u4E8E\u672C\u673A\u6D4B\u8BD5", "Test on local host")))))))), (c.visited > 0 || !c.services?.length) && /* @__PURE__ */ import_react5.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react5.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react5.default.createElement("h3", null, t("\u78C1\u76D8\u6743\u91CD", "Files"), " \xB7 ", hits.length), /* @__PURE__ */ import_react5.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react5.default.createElement(Checkbox, { value: paths, onChange: setPaths }, t("\u663E\u793A\u8DEF\u5F84", "Show paths")), /* @__PURE__ */ import_react5.default.createElement("input", { value: search, onChange: (e) => {
    more(40);
    setSearch(e.target.value);
  }, placeholder: t("\u6309\u540D\u79F0\u7B5B\u9009", "Filter by name") }))), /* @__PURE__ */ import_react5.default.createElement("p", null, t("\u5DF2\u68C0\u67E5", "Checked"), " ", c.visited, "\u3000\xB7\u3000", t("\u8DF3\u8FC7", "Skipped"), " ", c.skipped, " ", c.truncated && t("\u5DF2\u8FBE\u5230\u626B\u63CF\u4E0A\u9650\u3002", "Scan limit reached.")), /* @__PURE__ */ import_react5.default.createElement("div", { className: "table" }, /* @__PURE__ */ import_react5.default.createElement("table", null, /* @__PURE__ */ import_react5.default.createElement("thead", null, /* @__PURE__ */ import_react5.default.createElement("tr", null, /* @__PURE__ */ import_react5.default.createElement("th", null, t("\u540D\u79F0", "Name")), /* @__PURE__ */ import_react5.default.createElement("th", null, t("\u683C\u5F0F", "Format")), /* @__PURE__ */ import_react5.default.createElement("th", null, t("\u5927\u5C0F", "Size")), /* @__PURE__ */ import_react5.default.createElement("th", null, t("\u6587\u4EF6\u6570", "Files")), /* @__PURE__ */ import_react5.default.createElement("th", null))), /* @__PURE__ */ import_react5.default.createElement("tbody", null, hits.slice(0, limit).map((f) => /* @__PURE__ */ import_react5.default.createElement("tr", { key: f.path }, /* @__PURE__ */ import_react5.default.createElement("td", { className: "wrap" }, f.name, paths && /* @__PURE__ */ import_react5.default.createElement("p", null, f.path)), /* @__PURE__ */ import_react5.default.createElement("td", null, f.kind), /* @__PURE__ */ import_react5.default.createElement("td", null, bytes(f.bytes)), /* @__PURE__ */ import_react5.default.createElement("td", null, f.files, f.complete === false && t(" \xB7 \u4E0D\u5B8C\u6574", " \xB7 incomplete")), /* @__PURE__ */ import_react5.default.createElement("td", null, /* @__PURE__ */ import_react5.default.createElement(Btn, { kind: "small", disabled: f.complete === false, onClick: () => planner(f) }, t("\u4F30\u7B97", "Estimate")))))))), hits.length > limit && /* @__PURE__ */ import_react5.default.createElement(Btn, { onClick: () => more(limit + 40) }, t("\u52A0\u8F7D\u66F4\u591A", "Load more")))));
}

// src/manage.jsx
var defaults = [
  ["openai", "OpenAI compatible", "https://api.openai.com/v1"],
  ["anthropic", "Anthropic Messages", "https://api.anthropic.com/v1"],
  ["gemini", "Gemini", "https://generativelanguage.googleapis.com/v1beta"],
  ["ollama", "Ollama", "http://127.0.0.1:11434"]
];
var blank = { id: "", name: "", protocol: "openai", url: defaults[0][2], models: [] };
function ProviderForm({ source, onClose }) {
  const { t, s, busy, run, refresh, notify } = useStudio();
  const [v, set] = (0, import_react6.useState)({ ...source, models: source.models.join("\n") });
  const [secret, setSecret] = (0, import_react6.useState)(""), [keep, setKeep] = (0, import_react6.useState)(!!source.id && source.keyState !== "empty"), [remember, setRemember] = (0, import_react6.useState)(source.keyState === "protected");
  const [error, setError] = (0, import_react6.useState)("");
  function patch(p) {
    if ("url" in p || "protocol" in p) {
      setSecret("");
      setKeep(false);
      setRemember(false);
    }
    set({ ...v, ...p });
  }
  const operation = (read) => run(async () => {
    try {
      setError("");
      const record = { id: v.id.trim(), name: v.name.trim(), protocol: v.protocol, url: v.url.trim(), models: v.models.split("\n").map((m) => m.trim()).filter(Boolean) };
      const result = await rpc(read ? "provider.models" : "provider.save", { record, id: source.id || null, key: secret, remember, keep });
      if (read) {
        patch({ models: result.join("\n") });
        return;
      }
      await refresh();
      notify(t("\u63D0\u4F9B\u5546\u5DF2\u4FDD\u5B58", "Provider saved"));
      onClose();
    } catch (e) {
      setError(errorText(e.message, t));
    }
  }, read ? t("\u6B63\u5728\u8BF7\u6C42\u6A21\u578B\u5217\u8868\u2026", "Fetching model list\u2026") : t("\u6B63\u5728\u4FDD\u5B58\u2026", "Saving\u2026"));
  return /* @__PURE__ */ import_react6.default.createElement(Modal, { title: source.id ? t("\u7F16\u8F91\u63D0\u4F9B\u5546", "Edit provider") : t("\u6DFB\u52A0\u63D0\u4F9B\u5546", "Add provider"), onClose }, error && /* @__PURE__ */ import_react6.default.createElement(Notice, { tone: "warning" }, error), /* @__PURE__ */ import_react6.default.createElement("div", { className: "grid" }, /* @__PURE__ */ import_react6.default.createElement(Field, { name: "ID" }, /* @__PURE__ */ import_react6.default.createElement("input", { value: v.id, disabled: !!source.id, placeholder: "my-local", onChange: (e) => patch({ id: e.target.value }) })), /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u540D\u79F0", "Name") }, /* @__PURE__ */ import_react6.default.createElement("input", { value: v.name, onChange: (e) => patch({ name: e.target.value }) }))), /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u534F\u8BAE", "Protocol") }, /* @__PURE__ */ import_react6.default.createElement("select", { value: v.protocol, onChange: (e) => patch({ protocol: e.target.value, url: defaults.find((x) => x[0] === e.target.value)[2] }) }, defaults.map(([id, title]) => /* @__PURE__ */ import_react6.default.createElement("option", { key: id, value: id }, title)))), /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u6839\u5730\u5740", "Base URL"), hint: t("\u8FDC\u7A0B\u670D\u52A1\u4F7F\u7528 HTTPS\u3002\u66F4\u6362\u5730\u5740\u6216\u534F\u8BAE\u9700\u8981\u91CD\u65B0\u8F93\u5165\u5BC6\u94A5\u3002", "Use HTTPS for remote services. Changing the URL or protocol clears the key.") }, /* @__PURE__ */ import_react6.default.createElement("input", { value: v.url, onChange: (e) => patch({ url: e.target.value }) })), /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("API \u5BC6\u94A5", "API key") }, /* @__PURE__ */ import_react6.default.createElement("input", { type: "password", autoComplete: "new-password", placeholder: keep ? t("\u5DF2\u4FDD\u5B58\uFF0C\u7559\u7A7A\u6CBF\u7528", "Leave blank to keep the saved key") : t("\u672C\u5730\u670D\u52A1\u53EF\u7559\u7A7A", "Optional for local services"), value: secret, onChange: (e) => {
    setSecret(e.target.value);
    setKeep(false);
  } })), keep && /* @__PURE__ */ import_react6.default.createElement(Checkbox, { value: keep, onChange: setKeep }, t("\u6CBF\u7528\u5DF2\u4FDD\u5B58\u7684\u5BC6\u94A5", "Retain the saved key")), s.platform === "Windows" && (keep || secret) && /* @__PURE__ */ import_react6.default.createElement(Checkbox, { value: remember, onChange: setRemember }, t("\u4F7F\u7528 Windows DPAPI \u52A0\u5BC6\u4FDD\u5B58\u5BC6\u94A5", "Remember with Windows DPAPI")), /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u6A21\u578B ID \xB7 \u6BCF\u884C\u4E00\u4E2A", "Model IDs \xB7 one per line") }, /* @__PURE__ */ import_react6.default.createElement("textarea", { value: v.models, onChange: (e) => patch({ models: e.target.value }) })), /* @__PURE__ */ import_react6.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react6.default.createElement(Btn, { disabled: !!busy || !v.id || !v.name, onClick: () => operation(true) }, t("\u83B7\u53D6\u53EF\u7528\u6A21\u578B", "Fetch models")), /* @__PURE__ */ import_react6.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react6.default.createElement(Btn, { onClick: onClose }, t("\u53D6\u6D88", "Cancel")), /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "primary", disabled: !!busy || !v.id || !v.name, onClick: () => operation(false) }, t("\u4FDD\u5B58", "Save")))));
}
function Providers() {
  const { s, t, busy, invoke, reviewing, selection } = useStudio();
  const [editor, setEditor] = (0, import_react6.useState)(selection.service ? { ...blank, ...selection.service } : null);
  const [choice, select] = (0, import_react6.useState)(""), [model, setModel] = (0, import_react6.useState)(""), [prompt, setPrompt] = (0, import_react6.useState)(""), [reply, setReply] = (0, import_react6.useState)(null);
  const [stream, setStream] = (0, import_react6.useState)(true), [limit, setLimit] = (0, import_react6.useState)(128), [dialog, setDialog] = (0, import_react6.useState)(null);
  const p = s.providers.find((x) => x.id === choice) || s.providers[0];
  const which = p?.models.includes(model) ? model : p?.models[0] || "";
  const clear = () => {
    setReply(null);
    setModel("");
    setPrompt("");
  };
  return /* @__PURE__ */ import_react6.default.createElement(import_react6.default.Fragment, null, /* @__PURE__ */ import_react6.default.createElement(Heading, { title: t("\u6A21\u578B\u63D0\u4F9B\u5546", "Providers"), sub: t("\u4EC5\u4FDD\u5B58\u5728\u63D2\u4EF6\u5DE5\u4F5C\u533A\u3002\u9ED8\u8BA4\u5BC6\u94A5\u53EA\u5728\u5185\u5B58\u4E2D\u4F7F\u7528\uFF0C\u5173\u95ED\u5DE5\u4F5C\u533A\u540E\u9700\u91CD\u65B0\u586B\u5199\u3002", "Dedicated workspace. Session keys expire with the host unless saved using DPAPI.") }, /* @__PURE__ */ import_react6.default.createElement(Btn, { icon: "plus", kind: "primary", onClick: () => setEditor(blank) }, t("\u6DFB\u52A0\u63D0\u4F9B\u5546", "Add provider"))), !p ? /* @__PURE__ */ import_react6.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react6.default.createElement(Empty, { icon: "providers", title: t("\u8FDE\u63A5\u4E00\u4E2A\u6A21\u578B\u63D0\u4F9B\u5546", "Connect a provider"), desc: t("\u652F\u6301 OpenAI \u517C\u5BB9\u63A5\u53E3\u3001Anthropic\u3001Gemini \u548C Ollama\u3002\u53EF\u4ECE\u6A21\u578B\u5E93\u5E26\u5165\u672C\u673A\u670D\u52A1\u3002", "Supports OpenAI-compatible endpoints, Anthropic, Gemini and Ollama. Import a local service from Models.") }, /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "soft", onClick: () => setEditor({ ...blank, id: "ollama", name: "Ollama", protocol: "ollama", url: defaults[3][2] }) }, t("\u914D\u7F6E Ollama", "Set up Ollama")), /* @__PURE__ */ import_react6.default.createElement(Btn, { onClick: () => setEditor({ ...blank, id: "deepseek", name: "DeepSeek", url: "https://api.deepseek.com/v1" }) }, t("\u914D\u7F6E DeepSeek", "Set up DeepSeek")))) : /* @__PURE__ */ import_react6.default.createElement(import_react6.default.Fragment, null, s.providers.map((rec) => /* @__PURE__ */ import_react6.default.createElement("section", { key: rec.id, className: "panel" }, /* @__PURE__ */ import_react6.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react6.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react6.default.createElement("h3", null, rec.name), /* @__PURE__ */ import_react6.default.createElement("span", { className: "pill" }, rec.protocol), /* @__PURE__ */ import_react6.default.createElement("span", { className: "pill" }, rec.keyState === "empty" ? t("\u65E0\u5BC6\u94A5", "No key") : rec.keyState === "session" ? t("\u4F1A\u8BDD\u5BC6\u94A5", "Session key") : "DPAPI")), /* @__PURE__ */ import_react6.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "small", icon: "edit", onClick: () => setEditor(rec) }, t("\u7F16\u8F91", "Edit")), /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "small danger", onClick: () => setDialog({ remove: rec }) }, t("\u5220\u9664", "Delete")))), /* @__PURE__ */ import_react6.default.createElement("p", null, rec.url, "\u3000\xB7\u3000", rec.models.length, " ", t("\u4E2A\u6A21\u578B", "models")))), /* @__PURE__ */ import_react6.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react6.default.createElement("h3", null, t("\u5BF9\u8BDD\u6D4B\u8BD5", "Chat test")), /* @__PURE__ */ import_react6.default.createElement("div", { className: "grid" }, /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u63D0\u4F9B\u5546", "Provider") }, /* @__PURE__ */ import_react6.default.createElement("select", { value: p.id, onChange: (e) => {
    select(e.target.value);
    clear();
  } }, s.providers.map((x) => /* @__PURE__ */ import_react6.default.createElement("option", { key: x.id, value: x.id }, x.name)))), /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u6A21\u578B", "Model") }, /* @__PURE__ */ import_react6.default.createElement("select", { value: which, onChange: (e) => {
    setReply(null);
    setModel(e.target.value);
  } }, p.models.map((m) => /* @__PURE__ */ import_react6.default.createElement("option", { key: m, value: m }, m))))), !which && /* @__PURE__ */ import_react6.default.createElement(Notice, null, t("\u5148\u7F16\u8F91\u63D0\u4F9B\u5546\uFF0C\u83B7\u53D6\u6216\u586B\u5199\u6A21\u578B ID\u3002", "Edit this provider and add model IDs first.")), /* @__PURE__ */ import_react6.default.createElement("textarea", { value: prompt, maxLength: 8192, placeholder: t("\u8F93\u5165\u6D4B\u8BD5\u95EE\u9898\uFF0C\u53D1\u9001\u524D\u4F1A\u8981\u6C42\u786E\u8BA4\u3002", "Enter a test prompt. Confirmation required."), onChange: (e) => setPrompt(e.target.value) }), /* @__PURE__ */ import_react6.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react6.default.createElement(NumberBox, { label: t("\u8F93\u51FA\u4E0A\u9650", "Output cap"), max: 1024, value: limit, onChange: setLimit }), /* @__PURE__ */ import_react6.default.createElement(Checkbox, { value: stream, onChange: setStream }, t("\u6D41\u5F0F\u8BA1\u65F6", "Stream timing")), /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "primary", disabled: !!busy || reviewing || !prompt.trim() || !which, onClick: () => setDialog({ send: true }) }, t("\u53D1\u9001\u6D4B\u8BD5", "Send test"))), reviewing && /* @__PURE__ */ import_react6.default.createElement("p", { className: "gold" }, t("\u9884\u89C8\u4FDD\u62A4\u5DF2\u9501\u5B9A\u6A21\u578B\u8C03\u7528\u3002", "Chat disabled in review mode.")), reply && /* @__PURE__ */ import_react6.default.createElement(import_react6.default.Fragment, null, /* @__PURE__ */ import_react6.default.createElement("p", null, t("\u603B\u8017\u65F6", "Total"), " ", fmt(reply.elapsed_s, 3), " s \xB7 ", t("\u9996\u6BB5", "First text"), " ", fmt(reply.first_s, 3), " s \xB7 ", reply.output_tokens ?? "\u2014", " token"), /* @__PURE__ */ import_react6.default.createElement("pre", null, reply.text)))), editor && /* @__PURE__ */ import_react6.default.createElement(ProviderForm, { source: editor, onClose: () => {
    clear();
    setEditor(null);
  } }), dialog && /* @__PURE__ */ import_react6.default.createElement(Modal, { title: dialog.remove ? t("\u5220\u9664\u63D0\u4F9B\u5546", "Remove provider") : t("\u53D1\u9001\u5B9E\u9645\u8BF7\u6C42", "Send live request"), onClose: () => setDialog(null) }, /* @__PURE__ */ import_react6.default.createElement(Notice, { tone: "warning" }, dialog.remove ? dialog.remove.name + " \xB7 " + t("\u5C06\u5220\u9664\u6B64\u5DE5\u4F5C\u533A\u7684\u63D0\u4F9B\u5546\u548C\u5DF2\u4FDD\u5B58\u7684\u5BC6\u94A5\u3002", "Remove the provider and its saved key from this workspace.") : p.url + " \xB7 " + which + " \xB7 " + t("\u95EE\u9898\u5C06\u53D1\u9001\u81F3\u6B64\u670D\u52A1\uFF0C\u53EF\u80FD\u4EA7\u751F\u8D39\u7528\u3002", "Sends the prompt to this endpoint. Charges may apply.")), /* @__PURE__ */ import_react6.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react6.default.createElement(Btn, { onClick: () => setDialog(null) }, t("\u53D6\u6D88", "Cancel")), /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "primary", disabled: !!busy, onClick: () => {
    setDialog(null);
    if (dialog.remove) {
      invoke("provider.delete", { id: dialog.remove.id }, clear);
      return;
    }
    setReply(null);
    invoke("provider.chat", { id: p.id, model: which, prompt, limit, stream, confirm: true }, setReply, { sync: false });
  } }, t("\u786E\u8BA4", "Confirm")))));
}
function Api() {
  const { t, live, invoke, busy, run, reviewing, notify } = useStudio();
  const { api } = live;
  const [port, setPort] = (0, import_react6.useState)(api.port), [forward, setForward] = (0, import_react6.useState)(api.inference), [dialog, setDialog] = (0, import_react6.useState)(false);
  const active = api.running;
  const routes = [
    ["/health", "\u670D\u52A1\u72B6\u6001", "Health"],
    ["/api/v1/metrics", "\u5F53\u524D\u91C7\u6837", "Latest metrics"],
    ["/api/v1/history", "\u6700\u8FD1 300 \u4E2A\u91C7\u6837\u70B9", "Last 300 samples"],
    ["/api/v1/servers", "\u670D\u52A1\u5668\u540D\u79F0", "Server labels"],
    ["/api/v1/models", "\u672C\u5730\u6A21\u578B\u6E05\u5355", "Local model inventory"],
    ["/v1/models", "\u63D0\u4F9B\u5546\u6A21\u578B", "Provider models"]
  ];
  return /* @__PURE__ */ import_react6.default.createElement(import_react6.default.Fragment, null, /* @__PURE__ */ import_react6.default.createElement(Heading, { title: t("\u672C\u5730 API", "Local API"), sub: t("\u72EC\u7ACB\u7684 InferFit \u56DE\u73AF\u63A5\u53E3\uFF0C\u4F9B\u672C\u673A\u5E94\u7528\u8BFB\u53D6\u5DE5\u4F5C\u53F0\u6570\u636E\u3002\u9ED8\u8BA4\u5173\u95ED\u3002", "Optional InferFit loopback interface for local clients. Starts off.") }, /* @__PURE__ */ import_react6.default.createElement("span", { className: "pill " + (active ? "on" : "") }, /* @__PURE__ */ import_react6.default.createElement("i", null), active ? t("\u8FD0\u884C\u4E2D", "Running") : t("\u5DF2\u5173\u95ED", "Off"))), /* @__PURE__ */ import_react6.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react6.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react6.default.createElement("h3", null, "http://127.0.0.1:", active ? api.port : port), active && /* @__PURE__ */ import_react6.default.createElement(Btn, { icon: "copy", disabled: !!busy, onClick: () => run(async () => {
    const token = await rpc("api.token", { confirm: true });
    await navigator.clipboard.writeText(token);
    notify(t("\u4EE4\u724C\u5DF2\u590D\u5236\uFF0C\u505C\u7528\u63A5\u53E3\u540E\u5931\u6548\u3002", "Token copied. It expires when stopped."));
  }) }, t("\u590D\u5236\u4F1A\u8BDD\u4EE4\u724C", "Copy session token"))), /* @__PURE__ */ import_react6.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react6.default.createElement(Field, { name: t("\u76D1\u542C\u7AEF\u53E3", "Port") }, /* @__PURE__ */ import_react6.default.createElement("input", { type: "number", disabled: active, value: active ? api.port : port, min: 1, max: 65535, onChange: (e) => setPort(Number(e.target.value)) })), /* @__PURE__ */ import_react6.default.createElement(Checkbox, { value: active ? api.inference : forward, disabled: active || reviewing, onChange: setForward }, t("\u5141\u8BB8\u5BF9\u8BDD\u8F6C\u53D1\uFF08\u53EF\u80FD\u8BA1\u8D39\uFF09", "Enable chat forwarding (may incur costs)")), /* @__PURE__ */ import_react6.default.createElement(Btn, { disabled: !!busy || reviewing && !active, icon: active ? "stop" : "play", kind: active ? "danger" : "primary", onClick: () => active ? invoke("api.stop") : setDialog(true) }, active ? t("\u505C\u6B62\u63A5\u53E3", "Stop API") : t("\u542F\u52A8\u63A5\u53E3", "Start API"))), reviewing && /* @__PURE__ */ import_react6.default.createElement("p", { className: "gold" }, t("\u9884\u89C8\u4FDD\u62A4\u5DF2\u9501\u5B9A\u63A5\u53E3\u542F\u52A8\u3002", "API startup disabled in review mode.")), /* @__PURE__ */ import_react6.default.createElement(Notice, null, t("\u6BCF\u6B21\u542F\u52A8\u751F\u6210\u65B0\u4EE4\u724C\uFF0C\u6240\u6709\u8BF7\u6C42\u90FD\u9700\u643A\u5E26\u4EE4\u724C\u3002\u505C\u6B62\u540E\u7ACB\u5373\u5931\u6548\u3002\u8BF7\u52FF\u5C06\u4EE4\u724C\u653E\u5728 URL \u6216\u5171\u4EAB\u622A\u56FE\u4E2D\u3002", "A new token is required for every session. It expires on stop. Keep tokens out of URLs and screenshots.")), /* @__PURE__ */ import_react6.default.createElement("pre", null, "Authorization: Bearer <TOKEN>")), /* @__PURE__ */ import_react6.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react6.default.createElement("h3", null, t("\u63A5\u53E3\u5217\u8868", "Endpoints")), /* @__PURE__ */ import_react6.default.createElement("div", { className: "table" }, /* @__PURE__ */ import_react6.default.createElement("table", null, /* @__PURE__ */ import_react6.default.createElement("tbody", null, routes.map(([route, c, e]) => /* @__PURE__ */ import_react6.default.createElement("tr", { key: route }, /* @__PURE__ */ import_react6.default.createElement("td", { className: "accent" }, "GET"), /* @__PURE__ */ import_react6.default.createElement("td", null, /* @__PURE__ */ import_react6.default.createElement("code", null, route)), /* @__PURE__ */ import_react6.default.createElement("td", null, t(c, e)))), /* @__PURE__ */ import_react6.default.createElement("tr", null, /* @__PURE__ */ import_react6.default.createElement("td", { className: "gold" }, "POST"), /* @__PURE__ */ import_react6.default.createElement("td", null, /* @__PURE__ */ import_react6.default.createElement("code", null, "/v1/chat/completions")), /* @__PURE__ */ import_react6.default.createElement("td", null, api.inference ? t("\u5DF2\u5F00\u542F\u8F6C\u53D1", "Forwarding enabled") : t("\u8F6C\u53D1\u5DF2\u5173\u95ED", "Forwarding off"))))))), dialog && /* @__PURE__ */ import_react6.default.createElement(Modal, { title: t("\u786E\u8BA4\u542F\u52A8\u672C\u5730\u63A5\u53E3", "Confirm local API"), onClose: () => setDialog(false) }, /* @__PURE__ */ import_react6.default.createElement("p", null, "127.0.0.1:", port), /* @__PURE__ */ import_react6.default.createElement(Notice, { tone: forward ? "warning" : "" }, forward ? t("\u6301\u6709\u4EE4\u724C\u7684\u672C\u673A\u5E94\u7528\u80FD\u8C03\u7528\u5DF2\u914D\u7F6E\u7684\u6A21\u578B\uFF0C\u53EF\u80FD\u4EA7\u751F\u8D39\u7528\u3002", "Local clients with the token can use configured models. Charges may apply.") : t("\u4EC5\u63D0\u4F9B\u53EA\u8BFB\u63A5\u53E3\u3002", "Read-only endpoints only.")), /* @__PURE__ */ import_react6.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react6.default.createElement(Btn, { onClick: () => setDialog(false) }, t("\u53D6\u6D88", "Cancel")), /* @__PURE__ */ import_react6.default.createElement(Btn, { kind: "primary", onClick: () => {
    setDialog(false);
    invoke("api.start", { port, inference: forward, confirm: true });
  } }, t("\u786E\u8BA4\u542F\u52A8", "Start")))));
}

// src/history.jsx
var import_react7 = __toESM(require("react"), 1);
var metric = {
  prefill_tps: ["\u9884\u586B\u5145", "Prefill", "tok/s"],
  decode_tps: ["\u89E3\u7801", "Decode", "tok/s"],
  first_ms: ["\u9996\u6BB5\u7B49\u5F85", "First text", "ms", true],
  duration_s: ["\u603B\u8017\u65F6", "Duration", "s", true],
  end_tps: ["\u7AEF\u5230\u7AEF", "End-to-end", "tok/s"]
};
function Comparison({ report }) {
  const { t } = useStudio(), { stats, plan: p, hardware } = report;
  const [baseline, choose] = (0, import_react7.useState)(0);
  const rows = stats.rows;
  function download() {
    const table = rows.flatMap((r, i) => stats.metrics.map((k) => {
      const s = r.stats[k] || {};
      return [String.fromCharCode(65 + i), stats.matched, p.mode, k, s.median, s.low, s.high, s.cv];
    }));
    csv(["target", "matched", "mode", "metric", "median", "min", "max", "cv_pct"], table, "inferfit-summary.csv");
  }
  return /* @__PURE__ */ import_react7.default.createElement(import_react7.default.Fragment, null, /* @__PURE__ */ import_react7.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react7.default.createElement("h3", null, p.model), /* @__PURE__ */ import_react7.default.createElement("div", { className: "row" }, stats.matched && /* @__PURE__ */ import_react7.default.createElement("label", { className: "inline" }, t("\u57FA\u7EBF", "Baseline"), /* @__PURE__ */ import_react7.default.createElement("select", { value: baseline, onChange: (e) => choose(+e.target.value) }, rows.map((r, i) => /* @__PURE__ */ import_react7.default.createElement("option", { key: r.label, value: i }, r.label)))), /* @__PURE__ */ import_react7.default.createElement(Btn, { icon: "download", onClick: download }, t("\u8131\u654F\u6307\u6807 CSV", "Redacted CSV")))), /* @__PURE__ */ import_react7.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react7.default.createElement("span", { className: "pill on" }, p.mode.toUpperCase()), /* @__PURE__ */ import_react7.default.createElement("span", { className: "pill" }, p.repeats, t(" \u8F6E\u4E2D\u4F4D\u6570", " runs \xB7 median")), /* @__PURE__ */ import_react7.default.createElement("span", { className: "pill" }, p.mode === "gguf" ? p.threads + t(" \u7EBF\u7A0B", " threads") + " \xB7 PP" + p.input + " / TG" + p.output : "T " + p.temperature + " \xB7 top_p " + p.top_p + " \xB7 seed " + p.seed + " \xB7 " + p.output + " tokens"), /* @__PURE__ */ import_react7.default.createElement("small", null, timeLabel(report.created))), stats.matched ? /* @__PURE__ */ import_react7.default.createElement("p", null, t("\u767E\u5206\u6BD4\u8868\u793A\u76F8\u5BF9\u57FA\u7EBF\u7684\u53D8\u5316\u3002\u7EFF\u8272\u8868\u793A\u6539\u5584\u3002\u6BCF\u7EC4\u5217\u51FA\u8303\u56F4\u4E0E\u6837\u672C\u53D8\u5F02\u7CFB\u6570 CV\u3002", "Percentages show change from baseline. Green indicates improvement. Each range includes sample CV."), p.mode === "api" && t(" \u4EC5\u51ED\u6A21\u578B ID \u65E0\u6CD5\u786E\u8BA4\u6743\u91CD\u76F8\u540C\u3002", " API IDs cannot verify weight identity.")) : /* @__PURE__ */ import_react7.default.createElement(Notice, { tone: "warning" }, t("\u9010\u8F6E\u5DE5\u4F5C\u91CF\u6216\u540E\u7AEF\u53C2\u6570\u4E0D\u4E00\u81F4\uFF0C\u5DF2\u5173\u95ED\u6392\u540D\u3002", "Workloads or backend parameters differ. Ranking is hidden."), " ", stats.reasons.join(" / "))), /* @__PURE__ */ import_react7.default.createElement("div", { className: "grid" }, stats.metrics.map((k) => {
    const [cn, en, unit, lower] = metric[k];
    const max = Math.max(Number.EPSILON, ...rows.map((r) => r.stats[k]?.median ?? 0));
    const base = rows[baseline].stats[k]?.median;
    const comparable = !!base && stats.matched && rows.every((r) => r.stats[k]);
    return /* @__PURE__ */ import_react7.default.createElement("section", { key: k, className: "panel" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react7.default.createElement("h3", null, t(cn, en)), /* @__PURE__ */ import_react7.default.createElement("small", null, unit, " ", lower ? t("\u2193 \u8D8A\u4F4E\u8D8A\u597D", "\u2193 lower") : t("\u2191 \u8D8A\u9AD8\u8D8A\u597D", "\u2191 higher"))), rows.map((r, i) => {
      const s = r.stats[k], v = s?.median, delta = comparable ? 100 * (v / base - 1) : null, yes = lower ? delta < 0 : delta > 0;
      return /* @__PURE__ */ import_react7.default.createElement("div", { key: r.label }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "score" }, /* @__PURE__ */ import_react7.default.createElement("b", null, r.label), /* @__PURE__ */ import_react7.default.createElement("h3", null, fmt(v, 2)), /* @__PURE__ */ import_react7.default.createElement("span", { className: yes ? "accent" : "muted" }, !comparable ? "" : i === baseline ? t("\u57FA\u7EBF", "Base") : (delta > 0 ? "+" : "") + fmt(delta, 1) + "%")), /* @__PURE__ */ import_react7.default.createElement("div", { className: "gauge" }, /* @__PURE__ */ import_react7.default.createElement("div", { style: { width: (v || 0) / max * 100 + "%", background: i === baseline ? "var(--blue)" : "var(--mint)" } })), /* @__PURE__ */ import_react7.default.createElement("small", null, s ? fmt(s.low, 3) + " \u2013 " + fmt(s.high, 3) + "\u3000\xB7\u3000CV " + fmt(s.cv, 2) + (s.cv === null ? "" : "%") : t("\u7F3A\u5C11\u6709\u6548\u8BFB\u6570", "Unavailable")));
    }));
  })), /* @__PURE__ */ import_react7.default.createElement("details", { className: "details" }, /* @__PURE__ */ import_react7.default.createElement("summary", null, t("\u6D4B\u8BD5\u786C\u4EF6\u4E0E\u53C2\u6570", "Hardware and plan")), hardware.map((h) => /* @__PURE__ */ import_react7.default.createElement("p", { key: h.label }, h.label, " \xB7 ", h.cpu, " \xB7 ", h.gpu, " \xB7 ", fmt(h.ram_gib), " GiB")), /* @__PURE__ */ import_react7.default.createElement("pre", null, JSON.stringify(p, null, 2))));
}
function SensorPlayback({ rows }) {
  const { t } = useStudio();
  const [count, setCount] = (0, import_react7.useState)(120), [offset, setOffset] = (0, import_react7.useState)(0);
  const n = Math.min(count || rows.length, rows.length);
  const view = rows.slice(offset, offset + n);
  return /* @__PURE__ */ import_react7.default.createElement(import_react7.default.Fragment, null, /* @__PURE__ */ import_react7.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react7.default.createElement("span", { className: "pill amber" }, t("\u5386\u53F2\u56DE\u653E", "Playback")), /* @__PURE__ */ import_react7.default.createElement("b", null, clock(view[0].at), " \u2013 ", clock(view.at(-1).at)), /* @__PURE__ */ import_react7.default.createElement("small", null, offset + 1, "\u2013", offset + n, " / ", rows.length)), /* @__PURE__ */ import_react7.default.createElement("div", { className: "seg" }, [30, 60, 120, 0].map((v) => /* @__PURE__ */ import_react7.default.createElement(Btn, { key: v, kind: "small " + (count === v ? "active" : ""), onClick: () => {
    setOffset(0);
    setCount(v);
  } }, v || t("\u5168\u90E8", "All"))), /* @__PURE__ */ import_react7.default.createElement(Btn, { icon: "download", kind: "small", onClick: () => exportSamples(rows) }, "CSV"))), rows.length > n && /* @__PURE__ */ import_react7.default.createElement("div", { className: "historybar" }, /* @__PURE__ */ import_react7.default.createElement(Btn, { kind: "small", icon: "back", title: "Previous", onClick: () => setOffset(Math.max(0, offset - n)) }), /* @__PURE__ */ import_react7.default.createElement("input", { "aria-label": t("\u56DE\u653E\u7A97\u53E3", "Playback range"), type: "range", min: "0", max: rows.length - n, value: offset, onChange: (e) => setOffset(+e.target.value) }), /* @__PURE__ */ import_react7.default.createElement(Btn, { kind: "small", icon: "arrow", title: "Next", onClick: () => setOffset(Math.min(rows.length - n, offset + n)) }))), /* @__PURE__ */ import_react7.default.createElement(Dashboard, { points: view }));
}
function Inference({ report }) {
  const { t } = useStudio();
  return /* @__PURE__ */ import_react7.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react7.default.createElement("h3", null, report.model || "InferFit"), /* @__PURE__ */ import_react7.default.createElement("span", { className: "pill" }, report.status)), /* @__PURE__ */ import_react7.default.createElement("div", { className: "table" }, /* @__PURE__ */ import_react7.default.createElement("table", null, /* @__PURE__ */ import_react7.default.createElement("thead", null, /* @__PURE__ */ import_react7.default.createElement("tr", null, [t("\u8F93\u5165", "Input"), t("\u6709\u6548 / \u8BA1\u5212", "Valid / planned"), t("\u9996\u6BB5 ms", "First ms"), t("\u751F\u6210 token", "Output"), t("\u7AEF\u5230\u7AEF tok/s", "Total tok/s"), t("\u89E3\u7801 tok/s", "Decode tok/s")].map((v) => /* @__PURE__ */ import_react7.default.createElement("th", { key: v }, v)))), /* @__PURE__ */ import_react7.default.createElement("tbody", null, report.summary.map((r, i) => /* @__PURE__ */ import_react7.default.createElement("tr", { key: i }, /* @__PURE__ */ import_react7.default.createElement("td", null, r.target || t("\u539F\u6587\u6216\u77ED\u63D0\u793A", "Verbatim or short")), /* @__PURE__ */ import_react7.default.createElement("td", null, r.valid, " / ", r.planned), ["first_text_ms", "completion_tokens", "end_to_end_tps", "server_decode_tps"].map((k) => /* @__PURE__ */ import_react7.default.createElement("td", { key: k }, fmt(r[k]?.median, 2)))))))));
}
function category(item) {
  if (item.files.includes("comparison.json")) return "comparison";
  if (item.files.includes("telemetry.jsonl")) return "sensors";
  return "test";
}
function History() {
  const { s, t, busy, refresh, invoke, run, selection, go } = useStudio();
  const [report, show] = (0, import_react7.useState)(null), [source, setSource] = (0, import_react7.useState)(null);
  const [filter, setFilter] = (0, import_react7.useState)(selection.category || ""), [search, setSearch] = (0, import_react7.useState)("");
  const [file, setFile] = (0, import_react7.useState)("");
  const records = s.records.filter((r) => (!filter || category(r) === filter) && r.name.toLowerCase().includes(search.toLowerCase()));
  function open(item) {
    invoke("history.open", { id: item.id }, (data) => {
      show(data);
      setSource(item);
      setFile(item.files[0]);
      document.querySelector(".ifs .stage")?.scrollTo(0, 0);
    }, { sync: false });
  }
  (0, import_react7.useEffect)(() => {
    if (!selection.record) return;
    const item = s.records.find((r) => r.id === selection.record);
    if (item) open(item);
  }, [selection.record]);
  const upload = (f) => run(async () => {
    if (f.size > 32 * 1024 ** 2) throw Error("32 MiB");
    const answer = await rpc("history.upload", { name: f.name, content: await asBase64(f) });
    show(answer);
    setSource({ name: f.name, files: [] });
  });
  if (report) return /* @__PURE__ */ import_react7.default.createElement(import_react7.default.Fragment, null, /* @__PURE__ */ import_react7.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react7.default.createElement(Btn, { icon: "back", onClick: () => show(null) }, t("\u5386\u53F2\u8BB0\u5F55", "History")), /* @__PURE__ */ import_react7.default.createElement("h3", null, source.name)), source.files.length > 0 && /* @__PURE__ */ import_react7.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react7.default.createElement("select", { "aria-label": t("\u7ED3\u679C\u6587\u4EF6", "Result file"), value: file, onChange: (e) => setFile(e.target.value) }, source.files.map((f) => /* @__PURE__ */ import_react7.default.createElement("option", { key: f }, f))), /* @__PURE__ */ import_react7.default.createElement(Btn, { icon: "download", disabled: !!busy, onClick: () => invoke("history.download", { id: source.id, file }, saveFile, { sync: false }) }, t("\u4E0B\u8F7D", "Download")))), source.files.length > 0 && /* @__PURE__ */ import_react7.default.createElement("small", null, t("\u539F\u59CB\u4E0B\u8F7D\u53EF\u80FD\u542B\u786C\u4EF6\u3001\u6A21\u578B\u540D\u4E0E\u522B\u540D\u3002\u5206\u4EAB\u65F6\u8BF7\u4F18\u5148\u4F7F\u7528\u8131\u654F\u6307\u6807 CSV\uFF0C\u4ECD\u9700\u6838\u5BF9\u6570\u503C\u3002", "Raw downloads can include device and model details. Review metric values before sharing a redacted CSV.")), source.aliases?.length > 0 && /* @__PURE__ */ import_react7.default.createElement("small", null, source.aliases.map((a, i) => String.fromCharCode(65 + i) + " \xB7 " + a).join("\u3000")), report.kind === "comparison" && /* @__PURE__ */ import_react7.default.createElement(Comparison, { report }), report.kind === "inference" && /* @__PURE__ */ import_react7.default.createElement(Inference, { report }), report.kind === "details" && /* @__PURE__ */ import_react7.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react7.default.createElement("h3", null, t("\u7ED3\u679C\u8BE6\u60C5", "Result details")), /* @__PURE__ */ import_react7.default.createElement("pre", { style: { maxHeight: "66vh" } }, JSON.stringify(report.details, null, 2))), report.points?.length > 0 && /* @__PURE__ */ import_react7.default.createElement(SensorPlayback, { rows: report.points }));
  return /* @__PURE__ */ import_react7.default.createElement(import_react7.default.Fragment, null, /* @__PURE__ */ import_react7.default.createElement(Heading, { title: t("\u5386\u53F2\u8BB0\u5F55", "History"), sub: t("\u6253\u5F00\u8BB0\u5F55\u4E0D\u4F1A\u8FDE\u63A5\u76EE\u6807\u3001\u66FF\u6362\u5B9E\u65F6\u6570\u636E\u6216\u542F\u52A8\u4EFB\u52A1\u3002\u652F\u6301 JSON\u3001JSONL\u3001CSV \u548C ZIP\uFF0C\u5355\u4E2A\u6587\u4EF6\u6700\u5927 32 MiB\u3002", "Opening results leaves live data unchanged. JSON, JSONL, CSV and ZIP files up to 32 MiB.") }, /* @__PURE__ */ import_react7.default.createElement(Btn, { disabled: !!busy, onClick: () => run(refresh) }, t("\u5237\u65B0", "Refresh")), /* @__PURE__ */ import_react7.default.createElement(Picker, { accept: ".json,.jsonl,.csv,.zip", onPick: upload, kind: "primary" }, t("\u6253\u5F00\u672C\u5730\u6587\u4EF6", "Open file"))), /* @__PURE__ */ import_react7.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "seg" }, [["", "\u5168\u90E8", "All"], ["comparison", "\u591A\u673A\u5BF9\u6BD4", "Comparison"], ["sensors", "\u76D1\u63A7", "Monitor"], ["test", "\u6027\u80FD\u6D4B\u8BD5", "Tests"]].map(([key, c, e]) => /* @__PURE__ */ import_react7.default.createElement(Btn, { key, kind: filter === key ? "active" : "", onClick: () => setFilter(key) }, t(c, e)))), /* @__PURE__ */ import_react7.default.createElement("input", { placeholder: t("\u641C\u7D22\u8BB0\u5F55", "Search results"), value: search, onChange: (e) => setSearch(e.target.value) })), records.length ? /* @__PURE__ */ import_react7.default.createElement("div", { className: "table" }, /* @__PURE__ */ import_react7.default.createElement("table", null, /* @__PURE__ */ import_react7.default.createElement("thead", null, /* @__PURE__ */ import_react7.default.createElement("tr", null, /* @__PURE__ */ import_react7.default.createElement("th", null, t("\u8BB0\u5F55", "Record")), /* @__PURE__ */ import_react7.default.createElement("th", null, t("\u4FDD\u5B58\u65F6\u95F4", "Saved")), /* @__PURE__ */ import_react7.default.createElement("th", null, t("\u5927\u5C0F", "Size")), /* @__PURE__ */ import_react7.default.createElement("th", null))), /* @__PURE__ */ import_react7.default.createElement("tbody", null, records.map((r) => /* @__PURE__ */ import_react7.default.createElement("tr", { key: r.id }, /* @__PURE__ */ import_react7.default.createElement("td", { className: "wrap" }, /* @__PURE__ */ import_react7.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react7.default.createElement("span", { className: "accent" }, /* @__PURE__ */ import_react7.default.createElement(Icon, { name: category(r) === "sensors" ? "monitor" : category(r) === "comparison" ? "compare" : "test" })), /* @__PURE__ */ import_react7.default.createElement("b", null, r.name))), /* @__PURE__ */ import_react7.default.createElement("td", { className: "muted" }, timeLabel(r.time)), /* @__PURE__ */ import_react7.default.createElement("td", null, bytes(r.size)), /* @__PURE__ */ import_react7.default.createElement("td", { className: "ends" }, /* @__PURE__ */ import_react7.default.createElement(Btn, { disabled: !!busy, kind: "small soft", onClick: () => open(r) }, t("\u6253\u5F00", "Open")))))))) : /* @__PURE__ */ import_react7.default.createElement(Empty, { title: t("\u6682\u65E0\u5339\u914D\u8BB0\u5F55", "No matching records"), desc: t("\u5B9E\u65F6\u76D1\u63A7\u52FE\u9009\u201C\u8BB0\u5F55\u5230\u5386\u53F2\u201D\u540E\u542F\u52A8\u91C7\u6837\uFF0C\u4E5F\u53EF\u4EE5\u6253\u5F00\u5DF2\u6709\u7684 InferFit \u62A5\u544A\u3002", "Enable recording in Monitor or open a saved report.") }, /* @__PURE__ */ import_react7.default.createElement(Btn, { icon: "monitor", onClick: () => go("monitor") }, t("\u524D\u5F80\u76D1\u63A7", "Go to monitor")))));
}

// src/access.jsx
var import_react8 = __toESM(require("react"), 1);
var scopes = {
  sensors: ["\u8BFB\u53D6\u4F20\u611F\u5668", "Read sensors", "\u6309\u6240\u9009\u95F4\u9694\u8BFB\u53D6 CPU\u3001GPU\u3001\u5185\u5B58\u548C\u529F\u8017\u3002\u52FE\u9009\u8BB0\u5F55\u540E\u4FDD\u5B58\u81F3\u672C\u673A\u3002", "Read CPU, GPU, memory and power at the selected interval. Only record when selected."],
  ssh: ["\u8FDE\u63A5 SSH \u76EE\u6807", "Connect over SSH", "\u4EC5\u5BF9\u4F60\u9009\u62E9\u7684\u6863\u6848\u8FDB\u884C\u6821\u9A8C\u3001\u91C7\u6837\u6216\u6267\u884C\u786E\u8BA4\u8FC7\u7684\u4EFB\u52A1\u3002\u90E8\u5206\u4EFB\u52A1\u4F1A\u5411\u76EE\u6807\u4F20\u8F93\u4E34\u65F6 Python \u7A0B\u5E8F\u3002", "Use the selected profile for verification, monitoring or confirmed jobs. Some actions send a temporary Python helper."],
  files: ["\u8BFB\u53D6\u6A21\u578B\u76EE\u5F55", "Read model folders", "\u5217\u51FA DSH \u4E3B\u673A\u9ED8\u8BA4\u76EE\u5F55\u6216\u6307\u5B9A\u76EE\u5F55\u4E2D\u7684\u6A21\u578B\u6587\u4EF6\uFF0C\u5E76\u53EF\u8BFB\u53D6 GGUF \u5143\u6570\u636E\u3002", "List weight files under default or selected model directories and read GGUF metadata on the DSH host."],
  loopback: ["\u8BFB\u53D6\u672C\u673A\u6A21\u578B\u5217\u8868", "Query local models", "\u53EA\u67E5\u8BE2\u56DE\u73AF\u5730\u5740\u4E0A\u7684\u6A21\u578B\u5217\u8868\uFF0C\u4E0D\u53D1\u9001\u63A8\u7406\u8BF7\u6C42\u3002", "Query model lists on loopback endpoints without running inference."],
  inspect: ["\u6838\u5BF9\u76EE\u6807\u4E0E\u6A21\u578B", "Inspect targets", "\u8BFB\u53D6\u6240\u9009\u76EE\u6807\u7684\u786C\u4EF6\u548C\u6A21\u578B\u5217\u8868\uFF0C\u6216\u8BA1\u7B97 GGUF \u4E0E\u5F15\u64CE\u54C8\u5E0C\u3002", "Read hardware and model IDs or compute file checksums on selected targets."],
  compute: ["\u6267\u884C\u6027\u80FD\u6D4B\u8BD5", "Run benchmarks", "\u4F7F\u7528\u6240\u9009\u673A\u5668\u7684\u8BA1\u7B97\u8D44\u6E90\u3002\u6BCF\u6B21\u4EFB\u52A1\u4ECD\u9700\u5355\u72EC\u786E\u8BA4\uFF0C\u9884\u68C0\u4E0D\u542F\u52A8\u4EFB\u52A1\u3002", "Use the selected target\u2019s compute resources. Each task still requires confirmation."],
  provider: ["\u8BBF\u95EE\u6A21\u578B\u63D0\u4F9B\u5546", "Access provider", "\u5411\u6240\u586B\u670D\u52A1\u5730\u5740\u53D1\u9001\u8BF7\u6C42\u53CA\u8BE5\u5730\u5740\u7684\u5BC6\u94A5\u3002\u8BF7\u6838\u5BF9\u534F\u8BAE\u548C\u5730\u5740\u3002", "Send requests and the associated key to the configured endpoint. Check the address first."],
  chat: ["\u8C03\u7528\u6A21\u578B", "Call a model", "\u5C06\u8F93\u5165\u53D1\u7ED9\u6240\u9009\u6A21\u578B\u3002\u670D\u52A1\u5546\u53EF\u80FD\u8BA1\u8D39\u5E76\u6309\u5176\u653F\u7B56\u8BB0\u5F55\u6570\u636E\u3002", "Send input to the selected model. Provider charges and logging may apply."],
  bridge: ["\u5F00\u653E\u56DE\u73AF\u63A5\u53E3", "Open loopback API", "\u5728 127.0.0.1 \u63D0\u4F9B\u9700\u8981\u4EE4\u724C\u7684\u672C\u5730\u63A5\u53E3\u3002\u6301\u6709\u4EE4\u724C\u7684\u5E94\u7528\u53EF\u8BFB\u53D6\u76D1\u63A7\u4E0E\u6E05\u5355\u3002", "Local callers holding the token can read telemetry and inventories on 127.0.0.1."],
  forward: ["\u5141\u8BB8\u5BF9\u8BDD\u8F6C\u53D1", "Allow forwarding", "\u6301\u6709\u4EE4\u724C\u7684\u672C\u673A\u5E94\u7528\u53EF\u4F7F\u7528\u914D\u7F6E\u7684\u6A21\u578B\u548C\u5BC6\u94A5\u53D1\u8D77\u8BA1\u8D39\u8BF7\u6C42\u3002", "Local callers holding the token can make billable requests using saved providers."],
  restart: ["\u5141\u8BB8\u670D\u52A1\u91CD\u542F", "Allow service restarts", "\u4EC5\u5728\u7EF4\u62A4\u7A97\u53E3\u6267\u884C\u5DF2\u6388\u6743\u7684 Strata \u8C03\u5EA6\u64CD\u4F5C\uFF0C\u53EF\u80FD\u4E2D\u65AD\u670D\u52A1\u3002", "Strata tuning can interrupt service. Requires a maintenance window and host confirmation."]
};
function Access() {
  const { s, t, run, refresh, notify, busy, jobActive } = useStudio();
  const [view, display] = (0, import_react8.useState)(null), [request, prompt] = (0, import_react8.useState)(null);
  (0, import_react8.useEffect)(() => listenForPermission(prompt), []);
  const show = () => run(async () => display(await rpc("access.list")));
  function respond(answer) {
    prompt(null);
    request?.resolve(answer);
  }
  const rows = request?.scopes || view;
  return /* @__PURE__ */ import_react8.default.createElement(import_react8.default.Fragment, null, /* @__PURE__ */ import_react8.default.createElement(Btn, { icon: "check", kind: "small", disabled: !!busy, onClick: show }, t("\u6743\u9650", "Access")), rows && /* @__PURE__ */ import_react8.default.createElement(
    Modal,
    {
      title: request ? t("\u672C\u6B21\u9700\u8981\u7684\u6743\u9650", "Access requested") : t("\u6743\u9650\u4E0E\u8FD0\u884C\u73AF\u5883", "Permissions & runtime"),
      onClose: () => request ? respond(false) : display(null)
    },
    !request && /* @__PURE__ */ import_react8.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react8.default.createElement("span", { className: "pill" }, "Python ", s.python), /* @__PURE__ */ import_react8.default.createElement("span", { className: "pill" }, s.platform), /* @__PURE__ */ import_react8.default.createElement("span", { className: "pill" }, "OpenSSH ", s.openssh ? "\u2713" : "\u2014"), /* @__PURE__ */ import_react8.default.createElement("span", { className: "pill" }, "Paramiko ", s.password ? "\u2713" : "\u2014"), /* @__PURE__ */ import_react8.default.createElement("span", { className: "pill" }, "Core ", s.version)),
    /* @__PURE__ */ import_react8.default.createElement("p", null, t("\u6388\u6743\u4EC5\u5BF9\u5F53\u524D DSH \u8FDB\u7A0B\u4E2D\u7684\u6B64\u5DE5\u4F5C\u53F0\u6709\u6548\u3002\u91CD\u542F\u540E\u5931\u6548\u3002\u64A4\u9500\u5C06\u505C\u6B62\u76D1\u63A7\u548C\u672C\u5730 API\uFF0C\u4E0D\u5220\u9664\u6863\u6848\u6216\u7ED3\u679C\u3002", "Grants last for the current Studio host only. Revoking stops monitoring and the local API without deleting profiles or results.")),
    !rows.length && /* @__PURE__ */ import_react8.default.createElement(Notice, null, t("\u5C1A\u672A\u6388\u6743\u4EFB\u4F55\u8BBE\u5907\u6216\u7F51\u7EDC\u64CD\u4F5C\u3002", "No device or network operations granted.")),
    rows.map((k) => {
      const [cn, en, zhHelp, enHelp] = scopes[k] || [k, k, "", ""];
      return /* @__PURE__ */ import_react8.default.createElement("div", { key: k }, /* @__PURE__ */ import_react8.default.createElement("b", { className: "accent" }, t(cn, en)), /* @__PURE__ */ import_react8.default.createElement("p", null, t(zhHelp, enHelp)));
    }),
    request ? /* @__PURE__ */ import_react8.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react8.default.createElement(Btn, { onClick: () => respond(false) }, t("\u62D2\u7EDD", "Deny")), /* @__PURE__ */ import_react8.default.createElement(Btn, { kind: "primary", onClick: () => respond(true) }, t("\u5141\u8BB8\u672C\u6B21\u4F1A\u8BDD", "Allow for session"))) : /* @__PURE__ */ import_react8.default.createElement(import_react8.default.Fragment, null, jobActive && /* @__PURE__ */ import_react8.default.createElement("p", { className: "gold" }, t("\u6B63\u5728\u8FD0\u884C\u7684\u4EFB\u52A1\u4E0D\u4F1A\u88AB\u64A4\u9500\u6743\u9650\u4E2D\u65AD\u3002", "A running job is not interrupted by revocation.")), /* @__PURE__ */ import_react8.default.createElement("div", { className: "row right" }, /* @__PURE__ */ import_react8.default.createElement(Btn, { kind: "danger", disabled: !rows.length || !!busy, onClick: () => run(async () => {
      await rpc("access.reset");
      await refresh();
      display([]);
      notify(t("\u6743\u9650\u5DF2\u64A4\u9500", "Access revoked"));
    }) }, t("\u64A4\u9500\u5168\u90E8\u6743\u9650", "Revoke all")), /* @__PURE__ */ import_react8.default.createElement(Btn, { onClick: () => display(null) }, t("\u5173\u95ED", "Close"))))
  ));
}

// src/lite.jsx
var import_react9 = __toESM(require("react"), 1);
function Lite({ reason, onRetry }) {
  const { t, busy } = useStudio();
  const [live, toggle] = (0, import_react9.useState)(false), [points, update] = (0, import_react9.useState)([]), [hardware, inventory] = (0, import_react9.useState)({});
  const [error, fail] = (0, import_react9.useState)("");
  (0, import_react9.useEffect)(() => {
    if (!live) return;
    let subscribed = true, timer, prev;
    async function tick() {
      try {
        const frame = await rpc("lite.sample", { confirm: true });
        if (!subscribed) return;
        const { sample, cpu } = frame;
        if (prev && cpu.total > prev.total) {
          sample.cpu_pct = Math.min(100, Math.max(0, 100 * (1 - (cpu.idle - prev.idle) / (cpu.total - prev.total))));
        }
        prev = cpu;
        inventory(frame.hardware);
        update((rows) => [...rows.slice(-299), sample]);
        timer = setTimeout(tick, 2e3);
      } catch (e) {
        if (subscribed) {
          toggle(false);
          fail(e.message);
        }
      }
    }
    tick();
    return () => {
      subscribed = false;
      clearTimeout(timer);
    };
  }, [live]);
  return /* @__PURE__ */ import_react9.default.createElement(import_react9.default.Fragment, null, /* @__PURE__ */ import_react9.default.createElement(Heading, { title: "InferFit Studio \xB7 " + t("\u57FA\u7840\u76D1\u63A7", "Basic monitor") }, /* @__PURE__ */ import_react9.default.createElement(Btn, { disabled: !points.length, onClick: () => exportSamples(points) }, "CSV"), /* @__PURE__ */ import_react9.default.createElement(Btn, { kind: "primary", icon: live ? "stop" : "play", onClick: () => {
    fail("");
    toggle(!live);
  } }, live ? t("\u6682\u505C", "Pause") : t("\u5141\u8BB8\u8BFB\u53D6\u5E76\u5F00\u59CB\u76D1\u63A7", "Allow and monitor"))), /* @__PURE__ */ import_react9.default.createElement("p", null, t("\u4EC5\u8BFB\u53D6\u5F53\u524D\u4E3B\u673A CPU\u3001\u7CFB\u7EDF\u5185\u5B58\u548C\u53EF\u7528\u7684 NVIDIA \u8BFB\u6570\u3002\u5207\u79BB\u9875\u9762\u5373\u505C\u6B62\u3002", "Only reads CPU, memory and available NVIDIA counters on this host. Leaving the panel stops collection.")), /* @__PURE__ */ import_react9.default.createElement("section", { className: "panel" }, /* @__PURE__ */ import_react9.default.createElement("h3", null, t("\u542F\u7528\u5B8C\u6574\u5DE5\u4F5C\u53F0", "Enable the full workspace")), /* @__PURE__ */ import_react9.default.createElement("p", null, reason), /* @__PURE__ */ import_react9.default.createElement("p", null, t("\u5148\u5C1D\u8BD5\u91CD\u542F DSH\u3002\u4E5F\u53EF\u5B89\u88C5 Python 3.10+ \u5E76\u5728\u542F\u52A8 DSH \u524D\u5C06 INFERFIT_PYTHON \u8BBE\u4E3A\u89E3\u91CA\u5668\u7EDD\u5BF9\u8DEF\u5F84\u3002\u65E0\u9700 Qt\u3002", "Restart DSH after installing Python 3.10+, or set INFERFIT_PYTHON to its absolute path before launch. Qt is not required.")), /* @__PURE__ */ import_react9.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react9.default.createElement(Btn, { disabled: !!busy, onClick: () => {
    toggle(false);
    onRetry();
  } }, t("\u91CD\u65B0\u68C0\u6D4B Python", "Check Python again")))), error && /* @__PURE__ */ import_react9.default.createElement(Notice, { tone: "warning" }, error), /* @__PURE__ */ import_react9.default.createElement(Dashboard, { points: points.slice(-120), hw: hardware }));
}

// src/style.css
var style_default = '.ifs{\n --bg:#0e131c;--card:#171f2b;--edge:#2a3747;--field:#101722;--text:#e9eff7;--muted:#9aacc3;\n --mint:#56e0ba;--blue:#7aafff;--pu:#b594ff;--gold:#f9bb6a;--bad:#ffa18c;--tint:#1a3835;\n container:inferfit / inline-size;display:flex;flex-direction:column;flex:1 1 auto;width:100%;height:100%;min-height:0;min-width:0;\n color-scheme:dark;color:var(--text);background:var(--bg);font:14px/1.5 "Segoe UI","Microsoft YaHei UI",sans-serif;\n font-variant-numeric:tabular-nums;position:relative;overflow:hidden;isolation:isolate;-webkit-app-region:no-drag;\n}\n.ifs.ifexpanded{position:fixed;inset:0;z-index:2147483000}\n@scope (.ifs) {\n *,*::before,*::after{box-sizing:border-box;letter-spacing:normal}\n button,input,select,textarea{font:inherit;line-height:1.4;max-width:100%;color:inherit}\n svg{flex:none;display:block}svg:not(:root){overflow:visible}\n h2,h3,h4,p,article,section,main,pre{padding:0;margin:0;color:inherit}\n b,strong,h2,h3,h4{font-weight:620}\n h2{font-size:22px;line-height:1.3;letter-spacing:-.4px}h3{font-size:16px;line-height:1.45}h4{font-size:14px}\n p,small,.muted,.sub{color:var(--muted);font-size:13px;line-height:1.65;overflow-wrap:anywhere}\n small{font-size:12px}hr{border:none;border-top:1px solid var(--edge);margin:14px 0}\n input:not([type=checkbox],[type=radio],[type=range],[type=file]),textarea,select{\n    background:var(--field);border:1px solid #34445a;border-radius:8px;padding:8px 11px;min-height:36px;\n    min-width:0;box-shadow:none;outline-offset:2px;-webkit-user-select:text;user-select:text\n }\n input::placeholder,textarea::placeholder{color:#778ba3}\n input[type=checkbox],input[type=radio]{appearance:auto;margin:0;accent-color:var(--mint);width:15px;height:15px;flex:none}\n input[type=range]{appearance:auto;accent-color:var(--mint);width:100%}\n textarea{min-height:90px;resize:vertical}\n input[hidden],*[hidden]{display:none!important}\n button,select,summary,.check{cursor:pointer}\n button{display:inline-flex;align-items:center;justify-content:center;gap:7px;white-space:nowrap;flex:none;\n  border:none;border-radius:0;background:none;padding:0;text-align:center;box-shadow:none}\n .btn{padding:8px 12px;border:1px solid #344459;border-radius:8px;background:#202b3b;font-weight:510;min-height:35px;transition:background .12s,border-color .12s}\n .btn:hover:not(:disabled){background:#2d4058;border-color:#507493}\n .btn.primary{background:var(--mint);border-color:var(--mint);color:#082721;font-weight:650}\n .btn.primary:hover:not(:disabled){background:#80f0d1;border-color:#80f0d1}\n .btn.soft,.btn.active{background:var(--tint);color:var(--mint);border-color:#28534c}\n .btn.danger{background:#3a262a;border-color:#603a3b;color:var(--bad)}\n .btn.plain{background:none;border-color:transparent;color:var(--muted)}\n .btn.small{min-height:29px;padding:5px 9px;font-size:12px}\n :disabled{opacity:.44;cursor:not-allowed}\n :focus-visible{outline:2px solid var(--mint);outline-offset:2px}\n .bar,.row,header,nav,.brand,.pill,.check,.inline,.status{display:flex;align-items:center;gap:9px}\n .bar,.row,header{flex-wrap:wrap;min-width:0}.bar{justify-content:space-between}.right{margin-left:auto}\n .inline{gap:6px;color:var(--muted)}.check{color:#c4d1df;font-size:13px}\n header{padding:14px 22px 10px;padding-inline-start:max(22px,var(--dsh-frame-leading-clearance,0px));background:#131b27;flex:none;gap:14px}\n .brand{font-size:19px;font-weight:700;letter-spacing:-.6px;gap:6px;line-height:1.2}\n .brand span{background:var(--mint);color:#0a2c27;padding:4px;border-radius:9px;margin-right:3px}\n .brand b{font-weight:440;color:#b4c5d9}\n .target{gap:5px}.target select{max-width:min(230px,42cqw)}\n .pill{font-size:12px;line-height:1.25;gap:6px;background:#232e3d;color:#bccbdb;border-radius:6px;padding:7px 9px;white-space:nowrap}\n .pill i,.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:currentColor}\n .pill.on{color:var(--mint);background:var(--tint)}.pill.amber{color:var(--gold);background:#382e23}\n nav{gap:6px;overflow-x:auto;padding:0 17px;background:#131b27;border-bottom:1px solid var(--edge);flex:none;scrollbar-width:thin}\n nav button{position:relative;font-size:14px;font-weight:540;padding:12px 11px;color:#a4b6cc;gap:7px}\n nav button.selected,nav button:hover{color:var(--mint)}\n nav button.selected:after{content:"";position:absolute;bottom:0;left:5px;right:5px;height:3px;border-radius:2px;background:var(--mint)}\n .stage{overflow:auto;flex:1;overscroll-behavior:contain;scrollbar-color:#40526a transparent}\n main{display:flex;flex-direction:column;gap:15px;margin:0 auto;padding:22px 24px 36px;max-width:1580px}\n .sub{margin-top:-9px}.stack{display:flex;flex-direction:column;gap:13px;min-width:0}\n .panel,.card{padding:17px 18px;background:var(--card);border:1px solid var(--edge);border-radius:13px;min-width:0;overflow-wrap:anywhere}\n .panel{display:flex;flex-direction:column;gap:14px}\n .grid,.grid3,.grid4,.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}\n .grid3{grid-template-columns:repeat(3,minmax(0,1fr))}\n .grid4{grid-template-columns:repeat(4,minmax(0,1fr))}\n .fields{grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr))}\n .field{display:flex;flex-direction:column;gap:6px;min-width:0}.field span{color:#bccbde;font-weight:550;font-size:13px}\n .field>input,.field>select,.field>textarea{width:100%}.wide{grid-column:1/-1}.fill{flex:1;min-width:0}\n .notice{padding:12px 14px;background:#172c40;color:#b1d8ff;border:1px solid #25415a;border-radius:10px;line-height:1.65;font-size:13px;overflow-wrap:anywhere;white-space:pre-line}\n .notice.good{background:#15342e;border-color:#255649;color:#91eed5}\n .notice.warning{background:#362726;border-color:#593c38;color:#ffbdab}\n .accent{color:var(--mint)}.gold{color:var(--gold)}.bad{color:var(--bad)}\n .large{font-size:24px;line-height:1.4;font-weight:630;letter-spacing:-.5px}\n .gauge{background:#2b384b;height:6px;overflow:hidden;border-radius:4px;margin:7px 0}\n .gauge div{height:100%;background:var(--mint);border-radius:inherit;transition:width .3s}\n .kpi .large{font-size:clamp(21px,2.6cqw,32px);margin:7px 0 3px}\n .kpi small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n .sensor b{display:block;font-size:17px;margin:3px 0 8px}\n .legend{font-size:12px}.legend span{display:inline-flex;gap:5px;align-items:center}\n .chart{position:relative;margin:4px 0 0;min-height:0}\n .chart svg{width:100%;height:clamp(140px,15cqw,235px);display:block;overflow:hidden}\n .chart.mini svg{height:43px}\n .chart .tip{position:absolute;top:0;padding:7px 9px;border-radius:8px;background:#0b111bee;border:1px solid #354961;pointer-events:none;z-index:2;font-size:12px}\n .chart .none{position:absolute;inset:0;display:grid;place-content:center;color:var(--muted);font-size:12px}\n .historybar{display:flex;gap:13px;align-items:center;flex-wrap:wrap}.historybar input{flex:1;min-width:120px}\n .details{border-radius:10px;border:1px solid var(--edge);padding:12px 16px;background:#141e2a}\n summary{font-weight:580;color:#c9d9ea}summary::marker{color:var(--mint)}details[open]>summary{margin-bottom:12px}\n .table{width:100%;overflow:auto;scrollbar-width:thin}\n table{border-collapse:collapse;width:100%;font-size:13px;text-align:left;color:var(--text);white-space:nowrap}\n th,td{padding:10px 12px;border:0;border-bottom:1px solid var(--edge);text-align:left}\n th{font-weight:500;color:var(--muted);font-size:12px}\n td:first-child,th:first-child{padding-left:0}tbody tr:last-child td{border-bottom:0}\n .table tbody tr:hover{background:#1b2736}\n .wrap{white-space:normal;overflow-wrap:anywhere;min-width:130px}\n .empty{padding:32px 14px;display:flex;align-items:center;text-align:center;flex-direction:column;gap:12px}\n .empty p{max-width:580px}.empty .row{justify-content:center}\n .emptyIcon{color:var(--mint);border:1px solid #2a5b52;background:#1a3735;border-radius:14px;padding:13px}\n .status{position:absolute;bottom:18px;left:50%;transform:translateX(-50%);padding:10px 17px;border:1px solid #416457;color:#97f4d7;background:#18372ff5;border-radius:9px;box-shadow:0 7px 28px #0004;max-width:90%;z-index:20}\n .spinner{width:15px;height:15px;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;animation:if-rotate .95s linear infinite}\n .ifdialog{background:var(--card);border:1px solid #3a5066;margin:auto;inset:0;border-radius:16px;width:min(600px,92vw);padding:22px;max-height:90vh;overflow:auto;color:var(--text);font:inherit;box-shadow:0 10px 60px #0006}\n .ifdialog[open]{display:flex;flex-direction:column;gap:14px}\n .ifdialog::backdrop{background:#0009;backdrop-filter:blur(3px)}\n .ifdialog>*{flex-shrink:0}\n .log,pre{color:#c3d6ea;background:#0e151f;border:1px solid var(--edge);padding:13px;border-radius:8px;font:13px/1.65 Consolas,monospace;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;max-height:310px}\n .seg{display:flex;flex-wrap:wrap;gap:5px}\n .hostoption{display:flex;align-items:center;gap:11px;padding:12px;border:1px solid var(--edge);border-radius:9px;cursor:pointer}\n .hostoption.active{border-color:#3b8e79;background:#173532}\n .ends{text-align:right}\n .heroNum{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap}\n .chips{display:flex;flex-wrap:wrap;gap:7px}\n .capbar{display:flex;overflow:hidden;height:11px;background:#273549;border-radius:8px}\n .score{display:grid;grid-template-columns:minmax(70px,1fr) auto auto;gap:9px;align-items:baseline}\n @container inferfit (max-width:980px){\n  nav{gap:0;padding-inline:11px}\n  nav button{font-size:13px;padding:12px 9px;gap:5px}\n  main{padding:18px;gap:12px}.card,.panel{padding:14px}\n  .grid,.grid3,.grid4{gap:11px}\n  .grid3{grid-template-columns:repeat(2,minmax(0,1fr))}\n  header{gap:8px}.brand b{display:none}.target select{max-width:180px}\n }\n @container inferfit (max-width:780px){\n  nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));padding:0 8px 5px}\n  nav button{padding:8px 2px;overflow:hidden}\n  nav button.selected{background:var(--tint);border-radius:7px}nav button.selected:after{display:none}\n  .grid4{grid-template-columns:repeat(2,minmax(0,1fr))}\n  .brand b{display:none}header{padding-block:10px;padding-right:12px}\n  .grid:not(.keep),.grid3{grid-template-columns:1fr}\n  .chart svg{height:178px}.row{gap:7px}.btn{font-size:13px;padding:8px 10px}\n }\n @container inferfit (max-width:530px){\n   main{padding:13px 11px 24px}.panel,.card{padding:12px}.grid,.grid3,.grid4{gap:9px}\n   .brand{font-size:17px}.brand span{padding:1px}.target select{max-width:41cqw}.target{margin-left:auto}\n   .heading h2{font-size:19px}.right{margin-left:0}\n   nav button{font-size:12px;gap:3px}nav button svg{width:14px}\n   .field span{font-size:12px}.panel{gap:11px}.btn{font-size:12px}.large{font-size:20px}\n }\n @container inferfit (max-width:380px){nav button svg{display:none}.grid.keep{grid-template-columns:1fr}.target .btn{display:none}}\n}\n@keyframes if-rotate{to{transform:rotate(360deg)}}\n';

// src/app.jsx
var nav = [
  ["monitor", "\u5B9E\u65F6\u76D1\u63A7", "Monitor", Monitor],
  ["test", "\u6027\u80FD\u6D4B\u8BD5", "Benchmarks", Bench],
  ["compare", "\u591A\u673A\u5BF9\u6BD4", "Compare", Compare],
  ["servers", "\u670D\u52A1\u5668", "Servers", Servers],
  ["models", "\u6A21\u578B\u5E93", "Models", Models],
  ["providers", "\u63D0\u4F9B\u5546", "Providers", Providers],
  ["api", "\u672C\u5730 API", "Local API", Api],
  ["history", "\u5386\u53F2\u8BB0\u5F55", "History", History]
];
var memory = { page: "monitor", keepAlive: false, visible: false };
var noop = () => {
};
function Workbench() {
  const [data, setData] = (0, import_react10.useState)(null), [page, setPage] = (0, import_react10.useState)(memory.page), [busy, setBusy] = (0, import_react10.useState)(""), [error, setError] = (0, import_react10.useState)(""), [toast, setToast] = (0, import_react10.useState)(""), [selection, setSelection] = (0, import_react10.useState)({}), [expanded, setExpanded] = (0, import_react10.useState)(false), [pollError, setPollError] = (0, import_react10.useState)("");
  const lang = data?.settings.lang ?? "zh-CN", t = (zh, en) => lang === "en" ? en : zh;
  const active = (0, import_react10.useRef)(false), request = (0, import_react10.useRef)(0), desk = (0, import_react10.useRef)(null), tab = (0, import_react10.useRef)(null);
  const lease = (0, import_react10.useRef)(false), timer = (0, import_react10.useRef)(null), ready = (0, import_react10.useRef)(false);
  const [historyView, resetHistory] = (0, import_react10.useState)(0);
  const [limited, setLimited] = (0, import_react10.useState)("");
  const notify = (text) => {
    clearTimeout(timer.current);
    setToast(text);
    timer.current = setTimeout(() => setToast(""), 3600);
  };
  async function refresh() {
    const seq = ++request.current;
    let model;
    try {
      model = await rpc("init");
    } catch (err) {
      if (["python_missing", "python_version", "python_failed"].includes(err.message)) {
        if (seq === request.current && active.current) {
          ready.current = false;
          setData(null);
          setLimited(errorText(err.message, t));
          setError("");
        }
        return;
      }
      throw err;
    }
    if (seq === request.current && active.current) {
      ready.current = true;
      setData(model);
      setLimited("");
      setPollError("");
      setError("");
    }
    return model;
  }
  async function run(fn, label = t("\u5904\u7406\u4E2D\u2026", "Working\u2026")) {
    if (lease.current) return;
    lease.current = true;
    setBusy(label);
    setError("");
    setToast("");
    try {
      return await fn();
    } catch (err) {
      if (active.current) {
        setError(errorText(err.message, t));
        desk.current?.scrollTo(0, 0);
      }
    } finally {
      lease.current = false;
      if (active.current) setBusy("");
    }
  }
  async function invoke(op, args = {}, after, options = {}) {
    return run(async () => {
      const result = await rpc(op, args);
      if (options.sync !== false) await refresh();
      if (active.current) after?.(result);
      return result;
    }, options.label);
  }
  function go(key, opts = {}) {
    if (key === "history") resetHistory((n) => n + 1);
    setError("");
    setSelection(opts);
    memory.page = key;
    setPage(key);
    desk.current?.scrollTo(0, 0);
  }
  (0, import_react10.useEffect)(() => {
    active.current = true;
    memory.visible = true;
    let alive = true, handle;
    async function init() {
      try {
        await refresh();
      } catch (err) {
        if (alive) setError(errorText(err.message, t));
      }
    }
    init();
    async function poll() {
      try {
        if (ready.current && !lease.current && alive) {
          const seq = request.current;
          const next = await rpc("snapshot");
          if (alive && !lease.current && seq === request.current) {
            setPollError("");
            setData((prev) => {
              if (!prev) return prev;
              return { ...prev, snapshot: next };
            });
          }
        }
      } catch (err) {
        if (alive) {
          if (err.message === "worker_offline" || err.message === "workspace_busy") {
            ready.current = false;
            memory.keepAlive = false;
            setData(null);
            setError(errorText(err.message, t));
          } else setPollError(errorText(err.message, t));
        }
      } finally {
        if (alive) handle = setTimeout(poll, document.hidden ? 4e3 : 1e3);
      }
    }
    handle = setTimeout(poll, 1200);
    return () => {
      alive = false;
      active.current = false;
      memory.visible = false;
      clearTimeout(handle);
      clearTimeout(timer.current);
    };
  }, []);
  (0, import_react10.useEffect)(() => {
    tab.current?.querySelector(".selected")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [page]);
  (0, import_react10.useEffect)(() => {
    if (!expanded) return;
    const escape = (e) => {
      if (e.key === "Escape" && !desk.current?.querySelector("dialog[open]")) setExpanded(false);
    };
    document.addEventListener("keydown", escape);
    return () => document.removeEventListener("keydown", escape);
  }, [expanded]);
  const lastStatus = (0, import_react10.useRef)("");
  const status = data?.snapshot.job?.status;
  const targetChanged = data && data.snapshot.target !== data.settings.target;
  (0, import_react10.useEffect)(() => {
    if (targetChanged || lastStatus.current === "running" && status !== "running") refresh().catch(noop);
    lastStatus.current = status;
  }, [status, targetChanged]);
  const s = data?.settings, live = data?.snapshot, hosts = s ? [{ id: "local", name: t("\u672C\u673A", "Local"), port: 8080 }, ...s.servers] : [];
  if (live) memory.keepAlive = live.monitor || live.api.running;
  const host = hosts.find((x) => x.id === s?.target) || hosts[0];
  const Page = nav.find((row) => row[0] === page)[3];
  const ctx = {
    s,
    live,
    t,
    host,
    hosts,
    run,
    invoke,
    go,
    busy,
    refresh,
    notify,
    selection,
    catalog: data?.catalog,
    reviewing: s?.review,
    jobActive: status === "running"
  };
  return /* @__PURE__ */ import_react10.default.createElement(Studio.Provider, { value: ctx }, /* @__PURE__ */ import_react10.default.createElement("div", { className: "ifs" + (expanded ? " ifexpanded" : ""), lang }, /* @__PURE__ */ import_react10.default.createElement("style", null, style_default), data && /* @__PURE__ */ import_react10.default.createElement(import_react10.default.Fragment, null, /* @__PURE__ */ import_react10.default.createElement("header", null, /* @__PURE__ */ import_react10.default.createElement("div", { className: "brand" }, /* @__PURE__ */ import_react10.default.createElement("span", null, /* @__PURE__ */ import_react10.default.createElement(Icon, { name: "monitor", size: 23 })), "InferFit ", /* @__PURE__ */ import_react10.default.createElement("b", null, "Studio")), /* @__PURE__ */ import_react10.default.createElement("div", { className: "target row" }, /* @__PURE__ */ import_react10.default.createElement("select", { "aria-label": t("\u5F53\u524D\u76EE\u6807", "Target"), disabled: !!busy || status === "running", value: s.target, onChange: (e) => invoke("select", { target: e.target.value }, () => setSelection({})) }, hosts.map((h) => /* @__PURE__ */ import_react10.default.createElement("option", { key: h.id, value: h.id, disabled: h.invalid }, h.id === "local" ? h.name + " \xB7 " + s.platform : "SSH  /  " + h.name))), /* @__PURE__ */ import_react10.default.createElement(Btn, { icon: "servers", title: t("\u7BA1\u7406\u670D\u52A1\u5668", "Manage servers"), onClick: () => go("servers") })), /* @__PURE__ */ import_react10.default.createElement("div", { className: "row right" }, s.review && /* @__PURE__ */ import_react10.default.createElement("span", { className: "pill amber", title: t("\u5C4F\u853D\u8DD1\u5206\u3001\u6A21\u578B\u8C03\u7528\u548C API \u542F\u52A8", "Benchmarks, chat and API startup are disabled") }, t("\u9884\u89C8\u4FDD\u62A4", "Review")), status === "running" && /* @__PURE__ */ import_react10.default.createElement(Btn, { kind: "soft", onClick: () => go(live.job.mode === "compare" || live.job.mode === "probe" ? "compare" : "test") }, t("\u4EFB\u52A1\u8FD0\u884C\u4E2D", "Task running")), live.api.running && /* @__PURE__ */ import_react10.default.createElement(Btn, { kind: "soft", onClick: () => go("api") }, "API \xB7 ", live.api.port), /* @__PURE__ */ import_react10.default.createElement("span", { className: "pill " + (live.monitor ? "on" : "") }, /* @__PURE__ */ import_react10.default.createElement("i", null), live.monitor ? t("\u76D1\u63A7\u4E2D", "Live") : live.sequence ? t("\u5DF2\u6682\u505C", "Paused") : t("\u672A\u91C7\u6837", "Idle")), /* @__PURE__ */ import_react10.default.createElement(Access, null), /* @__PURE__ */ import_react10.default.createElement(Btn, { onClick: () => invoke("language", { lang: lang === "en" ? "zh-CN" : "en" }) }, t("EN", "\u4E2D\u6587")), /* @__PURE__ */ import_react10.default.createElement(Btn, { icon: "expand", title: t("\u5207\u6362\u5168\u5C4F", "Toggle full screen"), onClick: () => setExpanded(!expanded) }))), /* @__PURE__ */ import_react10.default.createElement("nav", { ref: tab }, nav.map(([key, cn, en]) => /* @__PURE__ */ import_react10.default.createElement("button", { key, "aria-current": page === key ? "page" : void 0, className: page === key ? "selected" : "", onClick: () => go(key) }, /* @__PURE__ */ import_react10.default.createElement(Icon, { name: key }), t(cn, en))))), /* @__PURE__ */ import_react10.default.createElement("div", { className: "stage", ref: desk }, /* @__PURE__ */ import_react10.default.createElement("main", null, (error || pollError) && /* @__PURE__ */ import_react10.default.createElement(Notice, { tone: "warning" }, /* @__PURE__ */ import_react10.default.createElement("div", { className: "bar" }, /* @__PURE__ */ import_react10.default.createElement("span", null, error || pollError), /* @__PURE__ */ import_react10.default.createElement("div", { className: "row" }, /* @__PURE__ */ import_react10.default.createElement(Btn, { disabled: !!busy, onClick: () => run(refresh) }, data ? t("\u5237\u65B0", "Refresh") : t("\u91CD\u65B0\u8FDE\u63A5", "Reconnect")), data && /* @__PURE__ */ import_react10.default.createElement(Btn, { icon: "x", "aria-label": "Dismiss", onClick: () => setError("") })))), data ? /* @__PURE__ */ import_react10.default.createElement(Page, { key: page + ":" + s.target + ":" + historyView }) : limited ? /* @__PURE__ */ import_react10.default.createElement(Lite, { reason: limited, onRetry: () => run(refresh) }) : !error ? /* @__PURE__ */ import_react10.default.createElement("p", null, "InferFit Studio \xB7 ", t("\u6B63\u5728\u52A0\u8F7D\u672C\u5730\u5DE5\u4F5C\u533A\u2026", "Loading workspace\u2026")) : null)), (busy || toast) && /* @__PURE__ */ import_react10.default.createElement("div", { className: "status", role: "status" }, busy ? /* @__PURE__ */ import_react10.default.createElement("span", { className: "spinner" }) : /* @__PURE__ */ import_react10.default.createElement(Icon, { name: "check" }), busy || toast)));
}
var inject = ["slots", "layout"];
function apply(ctx) {
  const id = "inferfit-studio";
  function Glyph({ size }) {
    return /* @__PURE__ */ import_react10.default.createElement(Icon, { name: "monitor", size });
  }
  ctx.slots.inject("main", () => ctx.slots.register({ name: "main", key: id }, Workbench));
  ctx.slots.inject("sidebar.panellist", () => ctx.slots.register({
    name: "sidebar.panellist",
    id,
    order: 5,
    label: () => "InferFit Studio"
  }, Glyph));
  ctx.effect(() => {
    let alive = true;
    const pulse = setInterval(() => {
      if (memory.keepAlive && !memory.visible) rpc("heartbeat").then((v) => {
        memory.keepAlive = v;
      }).catch(noop);
    }, 3e4);
    rpc("landing").then((open) => {
      if (open && alive && ctx.layout.panelInfo.getSnapshot().activePanelId == null) ctx.layout.selectPanel(id);
    }).catch(noop);
    return () => {
      alive = false;
      clearInterval(pulse);
    };
  }, "inferfit: optional local landing panel");
}

return module.exports},meta:()=>({})});
