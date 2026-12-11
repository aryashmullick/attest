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
