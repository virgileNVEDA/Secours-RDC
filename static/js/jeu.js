// Présentation uniquement : questions, correction, durée et score restent au serveur.
const clock = document.getElementById('game-clock');
if (clock) {
  const debut = performance.now();
  const restant = Number(clock.dataset.resteMs);
  let envoye = false;
  const afficher = () => {
    const ms = Math.max(0, restant - (performance.now() - debut));
    clock.textContent = String(Math.ceil(ms / 1000));
    document.getElementById('clock-unit').textContent = 'secondes restantes';
    if (ms <= 0 && !envoye) {
      envoye = true;
      document.querySelectorAll('#answer-form input, #answer-form button').forEach(el => el.disabled = true);
      document.getElementById('expiry-form').requestSubmit();
    }
  };
  afficher();
  setInterval(afficher, 200);
}
const partage = document.querySelector('[data-share-game]');
if (partage) partage.addEventListener('click', async () => {
  const url = new URL(partage.dataset.shareGame, window.location.origin).href;
  const status = document.getElementById('share-status');
  try {
    if (navigator.share) await navigator.share({title:'Jeux et défis · Secours RDC', url});
    else if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(url);
      status.textContent = 'Lien des jeux copié.';
    } else status.textContent = 'Lien des jeux : ' + url;
  } catch (erreur) {
    if (erreur.name !== 'AbortError') status.textContent = 'Lien des jeux : ' + url;
  }
});
