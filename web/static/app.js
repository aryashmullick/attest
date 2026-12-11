// Theme toggle: remembers the choice in localStorage.
document.getElementById("theme-toggle").addEventListener("click", function () {
  var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("attest-theme", next);
});

// Snapshot picker: option values are URLs the server built from its own allowlist.
var picker = document.getElementById("snapshot-picker");
if (picker) {
  picker.addEventListener("change", function () {
    window.location.href = picker.value;
  });
}

// AI explanation: fetched after the page loads, so the page itself never waits for the model.
// Inserted with textContent, never innerHTML: model output is untrusted text.
var aiPanel = document.getElementById("ai-panel");
if (aiPanel) {
  fetch(aiPanel.dataset.url)
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (data) {
      document.getElementById("ai-risk").textContent = data.risk;
      document.getElementById("ai-fix").textContent = data.fix;
      document.getElementById("ai-source").textContent = data.source === "ai"
        ? "Written by qwen2.5:7b running locally. The verdict above comes from the rule, not from this text."
        : "AI unavailable: showing the rule's own explanation instead.";
      document.getElementById("ai-loading").hidden = true;
      document.getElementById("ai-body").hidden = false;
    })
    .catch(function () {
      document.getElementById("ai-loading").textContent = "Explanation unavailable.";
    });
}
