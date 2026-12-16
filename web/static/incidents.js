// Incident queue + detail. Log lines, usernames and model output are untrusted text:
// everything is inserted with textContent, never innerHTML.

(function () {
  "use strict";
  var dataNode = document.getElementById("inc-data");
  if (!dataNode) return;
  var DATA = JSON.parse(dataNode.textContent);

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }
  function base() {
    return "/scan/" + encodeURIComponent(DATA.name) + "/incidents/" + encodeURIComponent(DATA.log) + "/";
  }

  var rows = Array.prototype.slice.call(document.querySelectorAll(".qrow"));
  var detail = document.getElementById("detail");
  var search = document.getElementById("search");
  var emptyMsg = document.getElementById("queue-empty");
  var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-kind]"));
  var state = { kind: "attacks", q: "", selected: null };
  var cache = {};

  // pickers: host and log are names from the server's allowlists
  var hostPicker = document.getElementById("snapshot-picker");
  var logPicker = document.getElementById("log-picker");
  function go(host, log) {
    location.href = "/scan/" + encodeURIComponent(host) + "/incidents?log=" + encodeURIComponent(log);
  }
  hostPicker.addEventListener("change", function () { go(hostPicker.value, DATA.log); });
  logPicker.addEventListener("change", function () { go(DATA.name, logPicker.value); });

  function matches(r) {
    if (state.kind === "attacks" && r.dataset.type === "background") return false;
    if (state.kind === "pending" && r.dataset.dx) return false;
    if (state.q && r.dataset.search.indexOf(state.q) === -1) return false;
    return true;
  }
  function visible() { return rows.filter(function (r) { return !r.hidden; }); }

  function apply() {
    var shown = 0;
    rows.forEach(function (r) { r.hidden = !matches(r); if (!r.hidden) shown++; });
    emptyMsg.hidden = shown !== 0;
    tabs.forEach(function (t) { t.setAttribute("aria-selected", String(t.dataset.kind === state.kind)); });
    var sel = rows.find(function (r) { return r.dataset.id === state.selected && !r.hidden; });
    if (!sel) {
      var first = visible()[0];
      select(first ? first.dataset.id : null, false);
    }
  }

  function select(id, scroll) {
    if (id === state.selected && detail.dataset.id === id) return;
    state.selected = id;
    rows.forEach(function (r) {
      var on = r.dataset.id === id;
      r.setAttribute("aria-selected", String(on));
      r.tabIndex = on ? 0 : -1;
      if (on && scroll) r.scrollIntoView({ block: "nearest" });
    });
    if (id && history.replaceState) history.replaceState(null, "", "?log=" + encodeURIComponent(DATA.log) + "#" + id);
    load(id);
  }

  function load(id) {
    detail.textContent = "";
    detail.dataset.id = id || "";
    if (!id) { detail.appendChild(el("p", "detail-placeholder", "No incident selected.")); return; }
    if (!cache[id]) {
      cache[id] = fetch(base() + encodeURIComponent(id)).then(function (r) {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      });
      cache[id].catch(function () { delete cache[id]; });
    }
    cache[id].then(function (inc) {
      if (detail.dataset.id !== id) return;
      render(inc);
      if (!inc.stored) runLive(inc);
    }).catch(function () {
      if (detail.dataset.id === id) detail.appendChild(el("p", "detail-placeholder", "Could not load this incident."));
    });
  }

  // ---------- rendering ----------
  function render(inc) {
    detail.textContent = "";
    detail.classList.remove("enter");
    void detail.offsetWidth;
    detail.classList.add("enter");

    var head = el("header", "d-head");
    var t = el("div", "d-title");
    t.appendChild(el("span", "sev sev-" + inc.severity, inc.severity));
    t.appendChild(el("span", "id", inc.id));
    head.appendChild(t);
    head.appendChild(el("h3", null, inc.type_label + " from " + inc.ip));
    var meta = el("div", "i-meta");
    meta.appendChild(el("span", null, inc.start + " → " + inc.end + " (" + inc.duration + ")"));
    meta.appendChild(el("span", null, inc.events + " events"));
    if (inc.failures) meta.appendChild(el("span", null, inc.failures + " failed passwords"));
    if (inc.accepted) meta.appendChild(el("span", null, inc.accepted + " successful login" + (inc.accepted > 1 ? "s" : "")));
    head.appendChild(meta);
    detail.appendChild(head);

    var rule = el("section", "rule sev-" + inc.severity);
    rule.appendChild(el("p", null, inc.reason));
    rule.appendChild(el("p", "why-foot", "Type and severity decided by fixed rules, not by AI."));
    detail.appendChild(rule);

    var box = el("section", "dxbox");
    box.id = "dxbox";
    detail.appendChild(box);
    if (inc.stored) renderDiagnosis(box, inc);
    else renderRunning(box);

    if (inc.usernames.length) {
      var us = el("section", "d-sec");
      us.appendChild(el("h4", null, "Usernames tried (" + (inc.usernames.length + inc.more_usernames) + ")"));
      var chips = el("div", "chips-plain");
      inc.usernames.forEach(function (u) { chips.appendChild(el("span", null, u)); });
      if (inc.more_usernames) chips.appendChild(el("span", null, "+" + inc.more_usernames + " more"));
      us.appendChild(chips);
      detail.appendChild(us);
    }

    var logs = el("section", "d-sec");
    var lh = el("h4", null, "Log lines" + (inc.hidden_lines ? " (first " + inc.lines.length + " of " + (inc.lines.length + inc.hidden_lines) + ")" : ""));
    logs.appendChild(lh);
    var ul = el("ul", "loglines");
    ul.id = "loglines";
    inc.lines.forEach(function (l) {
      var li = el("li", l.cited ? "cited" : null);
      li.dataset.n = l.n;
      li.appendChild(el("span", "ln", l.n));
      li.appendChild(el("span", "lt", l.time));
      li.appendChild(el("span", "ty", l.type));
      li.appendChild(el("span", "tx", l.text));
      ul.appendChild(li);
    });
    logs.appendChild(ul);
    detail.appendChild(logs);

    if (inc.stored) renderAudit(inc.stored);
  }

  function renderRunning(box) {
    var h = el("header", "dxbox-head");
    h.appendChild(el("h4", null, "Diagnosis"));
    box.appendChild(h);
    var b = el("div", "dxbox-body");
    var r = el("div", "running");
    r.appendChild(el("span", "spinner"));
    r.appendChild(el("span", null, "Not stored yet: the agent is investigating now (usually 5–30 s)…"));
    b.appendChild(r);
    box.appendChild(b);
  }

  function renderDiagnosis(box, inc) {
    var s = inc.stored, d = s.diagnosis;
    box.textContent = "";
    var h = el("header", "dxbox-head");
    h.appendChild(el("h4", null, "Diagnosis"));
    var badges = el("div", "badge-row");
    badges.appendChild(el("span", "badge " + s.source, s.source === "agent"
      ? "Agent · " + s.model + " · passed the guard"
      : "Fallback template · no model"));
    badges.appendChild(el("span", "badge", "confidence " + d.confidence));
    h.appendChild(badges);
    box.appendChild(h);

    var b = el("div", "dxbox-body enter");
    b.appendChild(el("p", "root", d.root_cause));

    var lk = el("div", "dx-sec");
    lk.appendChild(el("h5", null, "Configuration weaknesses on this host"));
    if (d.linked_findings.length) {
      var ul = el("ul", "linked");
      d.linked_findings.forEach(function (cid) {
        var c = DATA.checks[cid] || { title: "", status: "error" };
        var li = el("li");
        var a = el("a");
        a.href = "/scan/" + encodeURIComponent(DATA.name) + "#" + encodeURIComponent(cid);
        a.appendChild(el("span", "pill " + c.status, c.status === "error" ? "Can't check" : c.status.charAt(0).toUpperCase() + c.status.slice(1)));
        a.appendChild(el("span", "id", cid));
        a.appendChild(el("span", null, c.title));
        li.appendChild(a);
        ul.appendChild(li);
      });
      lk.appendChild(ul);
    } else {
      lk.appendChild(el("p", "dx-note", "None linked: no failed check on this host explains the attack."));
    }
    b.appendChild(lk);

    var fx = el("div", "dx-sec");
    fx.appendChild(el("h5", null, "Recommended fixes"));
    var ol = el("ol", "fixes");
    d.recommended_fixes.forEach(function (f) { ol.appendChild(el("li", null, f)); });
    fx.appendChild(ol);
    b.appendChild(fx);

    var ev = el("div", "dx-sec");
    ev.appendChild(el("h5", null, "Cited log lines"));
    var row = el("div", "cite-row");
    d.evidence_lines.forEach(function (n) {
      var c = el("button", "cite", "L" + n);
      c.type = "button";
      c.addEventListener("click", function () { jumpTo(n); });
      row.appendChild(c);
    });
    ev.appendChild(row);
    b.appendChild(ev);

    b.appendChild(el("p", "dx-note", (s.source === "agent"
      ? s.steps + " steps · " + s.blocked + " rejected by the guard or tool checks · "
      : "") + s.seconds + " s · " + s.created.replace("T", " ")));
    box.appendChild(b);
  }

  function jumpTo(n) {
    var li = document.querySelector('#loglines li[data-n="' + n + '"]');
    if (!li) return;
    li.scrollIntoView({ block: "center" });
    li.classList.remove("flash");
    void li.offsetWidth;
    li.classList.add("flash");
  }

  var OUTCOME_CLASS = { "ran": "ok", "accepted": "ok", "blocked": "bad", "rejected by guard": "bad", "model unavailable": "bad", "model error": "bad" };
  function renderAudit(s) {
    var sec = el("section", "d-sec");
    sec.appendChild(el("h4", null, "Audit trail"));
    var ul = el("ol", "audit");
    s.audit.forEach(function (a) {
      var li = el("li");
      li.appendChild(el("span", "st", a.step));
      var body = el("div");
      var what = a.action === "tool" ? a.tool + "(" + JSON.stringify(a.args || {}) + ")"
        : a.action === "final" ? "final answer"
        : a.action === "fallback" ? "fallback template"
        : a.action === "reply" ? "model reply" : a.action;
      body.appendChild(el("span", "what mono", what + " "));
      body.appendChild(el("span", "out " + (OUTCOME_CLASS[a.outcome] || "neutral"), a.outcome));
      if (a.why) body.appendChild(el("span", "why-line", a.why));
      li.appendChild(body);
      ul.appendChild(li);
    });
    sec.appendChild(ul);
    detail.appendChild(sec);
  }

  // ---------- live diagnosis for incidents with nothing stored ----------
  var live = {};
  function runLive(inc) {
    var id = inc.id;
    if (!live[id]) {
      live[id] = fetch(base() + encodeURIComponent(id) + "/diagnose", { method: "POST" }).then(function (r) {
        if (!r.ok) throw new Error(String(r.status));
        return r.json();
      });
      live[id].catch(function () { delete live[id]; });
    }
    live[id].then(function (fresh) {
      cache[id] = Promise.resolve(fresh);
      var row = rows.find(function (r) { return r.dataset.id === id; });
      if (row && fresh.stored) {
        row.dataset.dx = fresh.stored.source;
        row.querySelector(".dx").className = "dx dx-" + fresh.stored.source;
      }
      if (detail.dataset.id === id) render(fresh);
    }).catch(function () {
      if (detail.dataset.id !== id) return;
      var box = document.getElementById("dxbox");
      box.textContent = "";
      var b = el("div", "dxbox-body");
      b.appendChild(el("p", "dx-note", "The diagnosis could not run. The rule's verdict above still stands."));
      var retry = el("button", "btn", "Try again");
      retry.type = "button";
      retry.addEventListener("click", function () { renderRunningIn(box); runLive(inc); });
      b.appendChild(retry);
      box.appendChild(b);
    });
  }
  function renderRunningIn(box) { box.textContent = ""; renderRunning(box); }

  // ---------- wiring ----------
  rows.forEach(function (r) { r.addEventListener("click", function () { select(r.dataset.id, false); }); });
  tabs.forEach(function (t) { t.addEventListener("click", function () { state.kind = t.dataset.kind; apply(); }); });
  var typing;
  search.addEventListener("input", function () {
    clearTimeout(typing);
    typing = setTimeout(function () { state.q = search.value.trim().toLowerCase(); apply(); }, 60);
  });
  function move(step) {
    var vis = visible();
    if (!vis.length) return;
    var i = vis.findIndex(function (r) { return r.dataset.id === state.selected; });
    select(vis[Math.min(vis.length - 1, Math.max(0, i + step))].dataset.id, true);
  }
  var KINDS = { "1": "attacks", "2": "all", "3": "pending" };
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var inField = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName);
    if (e.key === "Escape") {
      if (inField) e.target.blur();
      search.value = ""; state.q = ""; state.kind = "attacks"; apply();
      return;
    }
    if (inField) return;
    if (e.key === "/") { e.preventDefault(); search.focus(); search.select(); }
    else if (e.key === "j" || e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "k" || e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (KINDS[e.key]) { state.kind = KINDS[e.key]; apply(); }
  });

  // start on #INC-xxx if given (showing it even if it is background), else the top of the queue
  var wanted = decodeURIComponent(location.hash.slice(1));
  var wantedRow = rows.find(function (r) { return r.dataset.id === wanted; });
  if (wantedRow && wantedRow.dataset.type === "background") state.kind = "all";
  state.selected = null;
  apply();
  if (wantedRow) select(wanted, true);
})();
