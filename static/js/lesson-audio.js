(() => {
  const start = document.getElementById("lesson-speak");
  const pause = document.getElementById("lesson-pause");
  const stop = document.getElementById("lesson-stop");
  const status = document.getElementById("lesson-audio-status");
  const article = document.getElementById("lecture");
  if (!start || !pause || !stop || !status || !article) return;

  const supported = "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
  if (!supported) {
    start.disabled = true;
    status.textContent = "La lecture vocale n’est pas disponible sur ce navigateur.";
    return;
  }

  let utterance = null;
  const reset = () => {
    start.textContent = "▶ Écouter la leçon";
    pause.disabled = true;
    stop.disabled = true;
    pause.textContent = "Pause";
  };

  start.addEventListener("click", () => {
    window.speechSynthesis.cancel();
    const text = article.innerText
      .replace(/\s+/g, " ")
      .trim();
    if (!text) {
      status.textContent = "Aucun texte à lire.";
      return;
    }
    utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "fr-FR";
    utterance.rate = 0.95;
    const voices = window.speechSynthesis.getVoices();
    const frenchVoice = voices.find((voice) => /^fr([_-]|$)/i.test(voice.lang));
    if (frenchVoice) utterance.voice = frenchVoice;
    utterance.onstart = () => {
      start.textContent = "Lecture en cours…";
      pause.disabled = false;
      stop.disabled = false;
      status.textContent = "Lecture audio en français.";
    };
    utterance.onend = () => {
      reset();
      status.textContent = "Lecture terminée.";
    };
    utterance.onerror = () => {
      reset();
      status.textContent = "La lecture vocale a été interrompue.";
    };
    window.speechSynthesis.speak(utterance);
  });

  pause.addEventListener("click", () => {
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
      pause.textContent = "Pause";
    } else {
      window.speechSynthesis.pause();
      pause.textContent = "Reprendre";
    }
  });

  stop.addEventListener("click", () => {
    window.speechSynthesis.cancel();
    reset();
    status.textContent = "Lecture arrêtée.";
  });

  window.addEventListener("pagehide", () => window.speechSynthesis.cancel());
})();
