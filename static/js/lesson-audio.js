(() => {
  const start = document.getElementById("lesson-speak");
  const pause = document.getElementById("lesson-pause");
  const stop = document.getElementById("lesson-stop");
  const status = document.getElementById("lesson-audio-status");
  const article = document.getElementById("lecture");
  if (!start || !pause || !stop || !status || !article) return;

  const synth = window.speechSynthesis;
  const supported = !!synth && "SpeechSynthesisUtterance" in window;
  if (!supported) {
    start.disabled = true;
    status.textContent = "La lecture vocale n’est pas prise en charge par ce navigateur.";
    return;
  }

  let chunks = [];
  let index = 0;
  let current = null;
  let runId = 0;
  let isPaused = false;

  const reset = () => {
    current = null;
    chunks = [];
    index = 0;
    isPaused = false;
    start.textContent = "▶ Écouter la leçon";
    pause.disabled = true;
    stop.disabled = true;
    pause.textContent = "Pause";
  };

  // Android Chrome peut interrompre les longues synthèses : lire de courts segments.
  const splitText = (value) => {
    const clean = value.replace(/\\s+/g, " ").trim();
    const sentences = clean.match(/[^.!?;]+[.!?;]*/g) || [clean];
    const result = [];
    let buffer = "";
    for (const sentence of sentences) {
      let rest = sentence.trim();
      while (rest.length > 190) {
        const cut = rest.lastIndexOf(" ", 190);
        const point = cut > 70 ? cut : 190;
        const part = rest.slice(0, point).trim();
        if (part) result.push(part);
        rest = rest.slice(point).trim();
      }
      if (!rest) continue;
      if ((buffer + " " + rest).trim().length > 190) {
        if (buffer) result.push(buffer);
        buffer = rest;
      } else {
        buffer = (buffer + " " + rest).trim();
      }
    }
    if (buffer) result.push(buffer);
    return result;
  };

  const speakNext = (token) => {
    if (token !== runId || isPaused) return;
    if (index >= chunks.length) {
      reset();
      status.textContent = "Lecture terminée.";
      return;
    }
    const part = chunks[index++];
    current = new SpeechSynthesisUtterance(part);
    current.lang = article.dataset.speechLocale || "fr-FR";
    current.rate = 0.9;
    current.pitch = 1;
    const voices = synth.getVoices();
    const wanted = (article.dataset.speechLocale || "fr-FR").toLowerCase();
    const base = wanted.split(/[-_]/)[0];
    const voice = voices.find(v => v.lang.toLowerCase() === wanted)
      || voices.find(v => v.lang.toLowerCase().startsWith(base + "-") || v.lang.toLowerCase().startsWith(base + "_"));
    if (voice) current.voice = voice;
    else if (base !== "fr") {
      reset();
      status.textContent = "Aucune voix " + wanted + " n’est installée sur cet appareil. Le texte reste disponible ; installez une voix compatible pour l’écouter.";
      return;
    }

    current.onstart = () => {
      if (token !== runId) return;
      start.textContent = "Lecture en cours…";
      pause.disabled = false;
      stop.disabled = false;
      status.textContent = "Lecture (" + current.lang + ") : partie " + index + " sur " + chunks.length + ".";
    };
    current.onend = () => {
      if (token !== runId) return;
      current = null;
      window.setTimeout(() => speakNext(token), 120);
    };
    current.onerror = (event) => {
      if (token !== runId) return;
      const reason = event && event.error ? event.error : "inconnue";
      // Certains moteurs signalent "interrupted" lors du passage entre segments.
      if (reason === "interrupted" && index < chunks.length && !isPaused) {
        current = null;
        window.setTimeout(() => speakNext(token), 250);
        return;
      }
      reset();
      status.textContent = "Erreur de lecture vocale (" + reason + "). Réessayez en gardant cette page ouverte.";
    };
    synth.speak(current);
  };

  start.addEventListener("click", () => {
    runId += 1;
    const token = runId;
    synth.cancel();
    const text = article.innerText || article.textContent || "";
    chunks = splitText(text);
    index = 0;
    isPaused = false;
    if (!chunks.length) {
      status.textContent = "Aucun texte à lire.";
      return;
    }
    pause.disabled = true;
    stop.disabled = false;
    status.textContent = "Préparation de la lecture dans la langue du contenu…";
    // Laisser Android vider la file après cancel() avant le premier segment.
    window.setTimeout(() => speakNext(token), 250);
  });

  pause.addEventListener("click", () => {
    if (synth.paused || isPaused) {
      isPaused = false;
      synth.resume();
      pause.textContent = "Pause";
      status.textContent = "Reprise de la lecture.";
    } else {
      isPaused = true;
      synth.pause();
      pause.textContent = "Reprendre";
      status.textContent = "Lecture en pause.";
    }
  });

  stop.addEventListener("click", () => {
    runId += 1;
    synth.cancel();
    reset();
    status.textContent = "Lecture arrêtée.";
  });

  window.addEventListener("pagehide", () => {
    runId += 1;
    synth.cancel();
  });
})();
