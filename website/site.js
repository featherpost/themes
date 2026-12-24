// Remembers grid or list. Everything works without it.
const list = document.getElementById("list");
try {
  if (localStorage.getItem("layout")) list.checked = localStorage.getItem("layout") === "list";
  list.addEventListener("change", () => localStorage.setItem("layout", list.checked ? "list" : "grid"));
} catch {
  // Storage is switched off: start with the grid.
}
