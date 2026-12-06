// Shake the auth card when the server returned validation errors; show/hide password.
document.addEventListener("DOMContentLoaded", () => {
  const card = document.querySelector(".auth");
  if (card && card.querySelector(".err")) card.classList.add("shake");
  document.querySelectorAll("[data-toggle]").forEach(b => b.addEventListener("click", () => {
    const i = document.getElementById(b.dataset.toggle);
    i.type = i.type === "password" ? "text" : "password";
  }));
});
