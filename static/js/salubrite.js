
document.getElementById("challengeForm").onsubmit = function (e) {
  e.preventDefault();
  const form = new FormData(this);
  document.getElementById("status").textContent = "Envoi en cours...";
  fetch("/api/challenge/", { method: "POST", body: form })
    .then(function (r) { return r.json(); })
    .then(function (data) {
      document.getElementById("status").textContent = data.ok
        ? "✅ Merci ! Ta participation est reçue et attend une revue."
        : "❌ " + (data.error || "Erreur");
      if (data.ok) setTimeout(function () { location.reload(); }, 1200);
    })
    .catch(function () {
      document.getElementById("status").textContent = "⚠️ Impossible d'envoyer. Réessaie.";
    });
};
