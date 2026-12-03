


/* =====================================================
   ELEMENTS
===================================================== */

const responseBox =
  document.getElementById("response");

const textInput =
  document.getElementById("textInput");

const preview =
  document.getElementById("preview");

const locStatus =
  document.getElementById("locStatus");

const camBtn =
  document.getElementById("camBtn");

const cameraBox =
  document.getElementById("cameraBox");

const cameraVideo =
  document.getElementById("cameraVideo");

const takePhoto =
  document.getElementById("takePhoto");

const closeCamera =
  document.getElementById("closeCamera");

const canvas =
  document.getElementById("canvas");

/* Jeton CSRF Django (obligatoire pour POST /api/ask/) */
const csrfToken =
  document.querySelector("[name=csrfmiddlewaretoken]").value;


let userLat = null;

let userLng = null;

let cameraStream = null;

let selectedImage = null;


/* =====================================================
   LOCALISATION
===================================================== */

if (navigator.geolocation) {

  navigator.geolocation.getCurrentPosition(

    (position) => {

      userLat =
        position.coords.latitude;

      userLng =
        position.coords.longitude;


      locStatus.textContent =
        "📍 Position détectée";

      locStatus.classList.add("ok");

    },

    () => {

      locStatus.textContent =
        "📍 Localisation non disponible";

    }

  );

}


/* =====================================================
   ENVOI A L'IA
===================================================== */

async function sendToAssistant(formData) {

  responseBox.textContent =
    "🤖 L'assistant analyse votre demande...";


  if (
    userLat !== null &&
    userLng !== null
  ) {

    formData.append(
      "latitude",
      userLat
    );

    formData.append(
      "longitude",
      userLng
    );

  }


  try {

    const res =
      await fetch(
        "/api/ask/",
        {
          method: "POST",
          headers: {
            "X-CSRFToken": csrfToken
          },
          body: formData
        }
      );


    const data =
      await res.json();


    if (data.error) {

      responseBox.textContent =
        "Erreur : " + data.error;

      return;

    }


    responseBox.textContent =
      data.advice;

    const locales = { fr: "fr-FR", ln: "ln-CD", sw: "sw-KE", kg: "kg-CD", lua: "lua-CD" };
    responseBox.dataset.voiceLocale = locales[data.langue_reponse || "fr"] || "fr-FR";

    speakResponse(
      data.advice
    );


  }

  catch (error) {

    responseBox.textContent =
      "Impossible de contacter l'assistant : "
      + error.message;

  }

}


/* =====================================================
   ENVOI TEXTE
===================================================== */

document
  .getElementById("sendText")
  .onclick = () => {


    const text =
      textInput.value.trim();


    if (!text) {

      return;

    }


    const formData =
      new FormData();


    formData.append(
      "text",
      text
    );


    sendToAssistant(
      formData
    );

};


/* =====================================================
   OUVRIR LA CAMERA
===================================================== */

camBtn.onclick = async () => {


  /*
   * On vérifie que le navigateur
   * possède l'API caméra.
   */

  if (
    !navigator.mediaDevices ||
    !navigator.mediaDevices.getUserMedia
  ) {

    responseBox.textContent =
      "La caméra n'est pas disponible dans ce navigateur.";

    return;

  }


  try {


    /*
     * Sur téléphone :
     * caméra arrière privilégiée.
     *
     * Sur PC :
     * webcam disponible utilisée.
     */

    cameraStream =
      await navigator.mediaDevices.getUserMedia({

        video: {

          facingMode: {
            ideal: "environment"
          }

        },

        audio: false

      });


    cameraVideo.srcObject =
      cameraStream;


    cameraBox.style.display =
      "block";


  }

  catch (error) {

    console.error(error);


    if (
      error.name === "NotAllowedError"
    ) {

      responseBox.textContent =
        "📷 L'accès à la caméra a été refusé. Autorisez la caméra dans votre navigateur.";

    }

    else if (
      error.name === "NotFoundError"
    ) {

      responseBox.textContent =
        "📷 Aucune caméra n'a été détectée sur cet appareil.";

    }

    else {

      responseBox.textContent =
        "📷 Impossible d'ouvrir la caméra : "
        + error.message;

    }

  }

};


/* =====================================================
   PRENDRE LA PHOTO
===================================================== */

takePhoto.onclick = () => {


  if (!cameraStream) {

    return;

  }


  /*
   * On récupère la taille réelle
   * de la vidéo.
   */

  canvas.width =
    cameraVideo.videoWidth;

  canvas.height =
    cameraVideo.videoHeight;


  const context =
    canvas.getContext("2d");


  context.drawImage(
    cameraVideo,
    0,
    0,
    canvas.width,
    canvas.height
  );


  /*
   * Transformation de l'image
   * en fichier JPEG.
   */

  canvas.toBlob(

    (blob) => {


      selectedImage =
        new File(
          [blob],
          "photo-secours.jpg",
          {
            type: "image/jpeg"
          }
        );


      /*
       * Affichage de l'aperçu.
       */

      preview.src =
        URL.createObjectURL(
          selectedImage
        );


      preview.style.display =
        "block";


      /*
       * Fermeture de la caméra.
       */

      stopCamera();


      /*
       * Envoi à l'assistant.
       */

      const formData =
        new FormData();


      formData.append(
        "image",
        selectedImage
      );


      formData.append(
        "text",
        textInput.value.trim()
      );


      sendToAssistant(
        formData
      );

    },

    "image/jpeg",

    0.90

  );

};


/* =====================================================
   FERMER LA CAMERA
===================================================== */

closeCamera.onclick = () => {

  stopCamera();

};


function stopCamera() {


  if (cameraStream) {


    cameraStream
      .getTracks()
      .forEach(
        (track) => {

          track.stop();

        }
      );


    cameraStream =
      null;

  }


  cameraVideo.srcObject =
    null;


  cameraBox.style.display =
    "none";

}


/* =====================================================
   MICRO
===================================================== */

let mediaRecorder;

let chunks = [];


const micro =
  document.getElementById("micro");


micro.onclick = async () => {


  try {


    if (
      mediaRecorder &&
      mediaRecorder.state === "recording"
    ) {


      mediaRecorder.stop();


      micro.innerHTML =
        '<span class="action-icon">🎙️</span>Parler';


      return;

    }


    const stream =
      await navigator.mediaDevices
      .getUserMedia({

        audio: true

      });


    mediaRecorder =
      new MediaRecorder(stream);


    chunks = [];


    mediaRecorder.ondataavailable =
      event => {

        chunks.push(
          event.data
        );

      };


    mediaRecorder.onstop =
      () => {


        stream
          .getTracks()
          .forEach(
            track => track.stop()
          );


        const blob =
          new Blob(
            chunks,
            {
              type: "audio/webm"
            }
          );


        const formData =
          new FormData();


        formData.append(
          "audio",
          blob,
          "question.webm"
        );


        sendToAssistant(
          formData
        );

      };


    mediaRecorder.start();


    micro.innerHTML =
      '<span class="action-icon">⏹️</span>Arrêter';


  }

  catch (error) {

    responseBox.textContent =
      "Le microphone n'est pas accessible.";

  }

};


/* =====================================================
   LECTURE REPONSE IA
===================================================== */

function speakResponse(text) {


  if (
    !("speechSynthesis" in window)
  ) {

    return;

  }


  speechSynthesis.cancel();


  const utterance =
    new SpeechSynthesisUtterance(
      text
    );


  const locale = responseBox.dataset.voiceLocale || "fr-FR";
  utterance.lang = locale;
  utterance.rate = 0.95;
  const base = locale.toLowerCase().split(/[-_]/)[0];
  const voices = speechSynthesis.getVoices();
  const voice = voices.find(item => item.lang.toLowerCase() === locale.toLowerCase())
    || voices.find(item => item.lang.toLowerCase().startsWith(base + "-") || item.lang.toLowerCase().startsWith(base + "_"));
  const audioStatus = document.getElementById("sos-audio-status");
  if (voice) {
    utterance.voice = voice;
    if (audioStatus) audioStatus.textContent = "";
  } else if (base !== "fr") {
    if (audioStatus) audioStatus.textContent = "Aucune voix " + locale + " n’est installée sur cet appareil. La réponse reste lisible à l’écran.";
    return;
  }
  speechSynthesis.speak(utterance);

}


/* =====================================================
   BOUTON ECOUTER
===================================================== */

document
  .getElementById("speakButton")
  .onclick = () => {


    const text =
      responseBox.textContent.trim();


    if (text) {

      speakResponse(
        text
      );

    }

};

