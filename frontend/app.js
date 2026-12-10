const button = document.getElementById("statusBtn");
const statusText = document.getElementById("statusText");

button.addEventListener("click", async () => {
  statusText.textContent = "Vérification en cours…";
  try {
    const response = await fetch("/health");
    const data = await response.json();
    statusText.textContent = response.ok
      ? "STEM AI fonctionne. Le socle web est opérationnel."
      : "Le serveur répond, mais un problème a été détecté.";
  } catch (error) {
    statusText.textContent = "Impossible de joindre le serveur. Vérifiez qu'il est démarré.";
  }
});
