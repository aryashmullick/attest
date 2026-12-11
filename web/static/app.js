// Attest explorer. Everything from the snapshot or the model is inserted with
// textContent, never innerHTML: both are untrusted text.

(function () {
  "use strict";

  // ---------- theme ----------
  var toggle = document.getElementById("theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("attest-theme", next);
    });
  }

  // ---------- small DOM helper ----------
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }
  function label(status) {
    return status === "error" ? "Can't check" : status.charAt(0).toUpperCase() + status.slice(1);
  }

  // ---------- AI explanation (shared by dashboard and the check page) ----------
  var aiCache = {};
  function fetchExplanation(url) {
    if (!aiCache[url]) {
      aiCache[url] = fetch(url).then(function (r) {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      });
      aiCache[url].catch(function () { delete aiCache[url]; });
    }
    return aiCache[url];
  }

  function renderAI(box, url) {
    box.textContent = "";
    var head = el("div", "ai-head");
    head.appendChild(el("h3", null, "Explanation"));
    head.appendChild(el("span", "ai-tag", "Local model · may contain mistakes"));
    box.appendChild(head);
    var body = el("div", "ai-body is-loading");
    body.appendChild(el("span", "skel"));
    body.appendChild(el("span", "skel short"));
    body.appendChild(el("span", "skel"));
    box.appendChild(body);
    fetchExplanation(url).then(function (data) {
      if (!box.isConnected) return;
      body.textContent = "";
      body.classList.remove("is-loading");
      var dl = el("dl", "ai-dl");
      dl.appendChild(el("dt", null, "Risk"));
      dl.appendChild(el("dd", null, data.risk));
      dl.appendChild(el("dt", null, "Fix"));
      dl.appendChild(el("dd", null, data.fix));
      body.appendChild(dl);
      body.appendChild(el("p", "ai-foot", data.source === "ai"
        ? "Written by qwen2.5:7b on this machine. The status above comes from the rule, not from this text."
        : "The local model is unavailable, so this is the rule's own explanation."));
    }).catch(function () {
      body.classList.remove("is-loading");
      body.textContent = "";
      body.appendChild(el("p", "ai-foot", "Explanation unavailable. The rule's reason above still applies."));
    });
  }

  // standalone check page (/scan/<name>/check/<id>)
  var aiPanel = document.getElementById("ai-panel");
  if (aiPanel) renderAI(aiPanel, aiPanel.dataset.url);

  // bars grow in once the first frame is drawn (skipped under reduced motion by CSS)
  requestAnimationFrame(function () {
    requestAnimationFrame(function () { document.documentElement.classList.add("ready"); });
  });

  // ---------- home page: machine list ----------
  var frows = Array.prototype.slice.call(document.querySelectorAll(".frow"));
  if (frows.length) {
    var cur = -1;
    function focusRow(i) {
      cur = Math.max(0, Math.min(frows.length - 1, i));
      frows.forEach(function (r, j) { r.classList.toggle("is-active", j === cur); });
      frows[cur].querySelector("a.machine").focus();
    }
    frows.forEach(function (r, i) {
      // the whole row opens the machine, not only the name
      r.addEventListener("click", function (e) {
        if (e.target.closest("a")) return;
        location.href = r.dataset.href;
      });
      r.addEventListener("focusin", function () { cur = i; });
    });
    document.addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
      if (e.key === "j" || e.key === "ArrowDown") { e.preventDefault(); focusRow(cur + 1); }
      else if (e.key === "k" || e.key === "ArrowUp") { e.preventDefault(); focusRow(cur - 1); }
    });
  }

  // ---------- dashboard ----------
  var dataNode = document.getElementById("dash-data");
  if (!dataNode) return;
  var DATA = JSON.parse(dataNode.textContent);
  var byId = {};
  DATA.findings.forEach(function (f) { byId[f.id] = f; });

  var list = document.getElementById("findings");
  var items = Array.prototype.slice.call(list.querySelectorAll(".finding"));
  var detail = document.getElementById("detail");
  var search = document.getElementById("search");
  var emptyMsg = document.getElementById("findings-empty");
  var chip = document.getElementById("active-filter");
  var chipLabel = document.getElementById("active-filter-label");
  var statusTabs = Array.prototype.slice.call(document.querySelectorAll("[data-status-filter]"));
  var matrixRows = Array.prototype.slice.call(document.querySelectorAll(".mrow"));
  var cells = Array.prototype.slice.call(document.querySelectorAll(".cell"));

  var state = { status: "all", control: null, req: null, q: "", selected: null };

  // snapshot + compare pickers: values are names from the server's allowlist
  var snapPicker = document.getElementById("snapshot-picker");
  var cmpPicker = document.getElementById("compare-picker");
  function go(name, vs) {
    var url = "/scan/" + encodeURIComponent(name);
    if (vs && vs !== name) url += "?vs=" + encodeURIComponent(vs);
    window.location.href = url;
  }
  if (snapPicker) snapPicker.addEventListener("change", function () { go(snapPicker.value, cmpPicker && cmpPicker.value); });
  if (cmpPicker) cmpPicker.addEventListener("change", function () { go(DATA.name, cmpPicker.value); });

  function searchable(f) {
    return (f.id + " " + f.title + " " + f.reason + " " + JSON.stringify(f.evidence)).toLowerCase();
  }
  var haystack = {};
  DATA.findings.forEach(function (f) { haystack[f.id] = searchable(f); });

  function matches(f) {
    if (state.status === "changed") {
      if (!(f.prev && f.prev !== f.status)) return false;
    } else if (state.status !== "all" && f.status !== state.status) return false;
    if (state.control && f.controls.indexOf(state.control) === -1) return false;
    if (state.req && !f.requirements.some(function (r) { return r.fw + " " + r.id === state.req; })) return false;
    if (state.q && haystack[f.id].indexOf(state.q) === -1) return false;
    return true;
  }

  function visibleItems() {
    return items.filter(function (li) { return !li.hidden; });
  }

  function apply() {
    var shown = 0;
    items.forEach(function (li) {
      var ok = matches(byId[li.dataset.id]);
      li.hidden = !ok;
      if (ok) shown++;
    });
    emptyMsg.hidden = shown !== 0;
    list.hidden = shown === 0;

    statusTabs.forEach(function (t) { t.setAttribute("aria-selected", String(t.dataset.statusFilter === state.status)); });

    var filterText = state.control ? "Control " + state.control : state.req ? state.req : "";
    chip.hidden = !filterText;
    chipLabel.textContent = filterText ? "Showing findings for " + filterText : "";

    matrixRows.forEach(function (r) { r.classList.toggle("is-active", r.dataset.control === state.control); });
    cells.forEach(function (c) { c.classList.toggle("is-active", c.dataset.filterReq === state.req); });

    // keep the selection if it is still visible, otherwise move to the first visible finding
    var sel = state.selected && items.find(function (li) { return li.dataset.id === state.selected && !li.hidden; });
    if (!sel) {
      var first = visibleItems()[0];
      select(first ? first.dataset.id : null, false);
    } else {
      highlightPath(byId[state.selected]);
    }
  }

  // light up the selected finding's path through the matrix: its controls and requirements
  function highlightPath(f) {
    matrixRows.forEach(function (r) { r.classList.toggle("is-linked", !!f && f.controls.indexOf(r.dataset.control) !== -1); });
    cells.forEach(function (c) {
      c.classList.toggle("is-linked", !!f && f.requirements.some(function (r) { return r.fw + " " + r.id === c.dataset.filterReq; }));
    });
  }

  function select(id, scroll) {
    state.selected = id;
    items.forEach(function (li) {
      var on = li.dataset.id === id;
      li.setAttribute("aria-selected", String(on));
      li.tabIndex = on ? 0 : -1;
      if (on && scroll) li.scrollIntoView({ block: scroll === "center" ? "center" : "nearest" });
    });
    var f = id ? byId[id] : null;
    highlightPath(f);
    renderDetail(f);
    if (id && history.replaceState) history.replaceState(null, "", "#" + id);
  }

  function evidenceValue(v) {
    if (v === null || v === undefined) return el("span", "muted", "(missing)");
    if (Array.isArray(v)) {
      if (!v.length) return el("span", "muted", "(none)");
      var wrap = el("div");
      v.forEach(function (x) { wrap.appendChild(el("div", null, String(x))); });
      return wrap;
    }
    if (typeof v === "object") return el("span", null, JSON.stringify(v));
    return el("span", null, String(v));
  }

  function renderDetail(f) {
    detail.textContent = "";
    detail.classList.remove("enter");
    if (!f) {
      detail.appendChild(el("p", "detail-placeholder", "Select a finding to see why it has its status, the evidence, and how to fix it."));
      return;
    }
    void detail.offsetWidth;  // restart the entrance transition
    detail.classList.add("enter");

    var head = el("header", "d-head");
    var title = el("div", "d-title");
    title.appendChild(el("span", "pill " + f.status, label(f.status)));
    title.appendChild(el("span", "id", f.id));
    if (f.prev && f.prev !== f.status) title.appendChild(el("span", "was " + f.prev, "was " + label(f.prev).toLowerCase()));
    head.appendChild(title);
    head.appendChild(el("h3", null, f.title));
    var full = el("a", "d-link", "Open as page");
    full.href = "/scan/" + encodeURIComponent(DATA.name) + "/check/" + encodeURIComponent(f.id);
    head.appendChild(full);
    detail.appendChild(head);

    var why = el("section", "why " + f.status);
    why.appendChild(el("h4", null, "Why"));
    why.appendChild(el("p", null, f.reason));
    why.appendChild(el("p", "why-foot", "Decided by a fixed rule, not by AI."));
    detail.appendChild(why);

    var ev = el("section", "d-sec");
    ev.appendChild(el("h4", null, "Evidence from the snapshot"));
    var table = el("table", "kv");
    Object.keys(f.evidence).forEach(function (k) {
      var tr = el("tr");
      tr.appendChild(el("th", null, k));
      var td = el("td");
      td.appendChild(evidenceValue(f.evidence[k]));
      tr.appendChild(td);
      table.appendChild(tr);
    });
    ev.appendChild(table);
    detail.appendChild(ev);

    var maps = el("section", "d-sec");
    maps.appendChild(el("h4", null, "Counts towards"));
    var ctlRow = el("div", "chips");
    f.controls.forEach(function (c) {
      var b = el("button", "chip-btn", c);
      b.type = "button";
      b.addEventListener("click", function () { setFilter({ control: c }); });
      ctlRow.appendChild(b);
    });
    maps.appendChild(ctlRow);
    var reqs = el("ul", "req-list");
    f.requirements.forEach(function (r) {
      var li = el("li");
      li.appendChild(el("span", "sdot " + r.status));
      li.appendChild(el("span", "req-fw", r.fw));
      li.appendChild(el("span", "id", r.id));
      li.appendChild(el("span", "req-text", r.text));
      reqs.appendChild(li);
    });
    if (f.requirements.length) maps.appendChild(reqs);
    detail.appendChild(maps);

    if (f.status !== "pass") {
      var ai = el("section", "ai");
      detail.appendChild(ai);
      renderAI(ai, "/scan/" + encodeURIComponent(DATA.name) + "/check/" + encodeURIComponent(f.id) + "/explain");
    }
  }

  function setFilter(patch) {
    state.control = "control" in patch ? patch.control : null;
    state.req = "req" in patch ? patch.req : null;
    apply();
  }

  // ---------- wiring ----------
  items.forEach(function (li) {
    li.addEventListener("click", function () { select(li.dataset.id, false); });
  });
  statusTabs.forEach(function (t) {
    t.addEventListener("click", function () { state.status = t.dataset.statusFilter; apply(); });
  });
  document.querySelectorAll("[data-filter-control]").forEach(function (b) {
    b.addEventListener("click", function () {
      var c = b.dataset.filterControl;
      setFilter({ control: state.control === c ? null : c });
    });
  });
  cells.forEach(function (b) {
    b.addEventListener("click", function () {
      var r = b.dataset.filterReq;
      setFilter({ req: state.req === r ? null : r });
    });
  });
  document.getElementById("clear-filter").addEventListener("click", function () { setFilter({}); });

  var typing;
  search.addEventListener("input", function () {
    clearTimeout(typing);
    typing = setTimeout(function () { state.q = search.value.trim().toLowerCase(); apply(); }, 60);
  });

  function move(step) {
    var vis = visibleItems();
    if (!vis.length) return;
    var i = vis.findIndex(function (li) { return li.dataset.id === state.selected; });
    var next = vis[Math.min(vis.length - 1, Math.max(0, i + step))];
    select(next.dataset.id, true);
  }

  var STATUS_KEYS = { "1": "all", "2": "fail", "3": "error", "4": "pass", "5": "changed" };
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var inField = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName);
    if (e.key === "Escape") {
      if (inField) e.target.blur();
      search.value = "";
      state.q = "";
      state.status = "all";
      setFilter({});
      return;
    }
    if (inField) return;
    if (e.key === "/") { e.preventDefault(); search.focus(); search.select(); }
    else if (e.key === "j" || e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "k" || e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (STATUS_KEYS[e.key] && document.querySelector('[data-status-filter="' + STATUS_KEYS[e.key] + '"]')) {
      state.status = STATUS_KEYS[e.key];
      apply();
    }
  });

  // start: honour a #CHECK-ID in the URL if it names a real finding, else the first one
  var wanted = decodeURIComponent(location.hash.slice(1));
  state.selected = byId[wanted] ? wanted : null;
  apply();
  if (state.selected) select(state.selected, "center");
})();
