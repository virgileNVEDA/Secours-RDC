// Un média déplacé ou devenu illisible ne doit pas laisser un bloc cassé.
document.querySelectorAll('[data-optional-media]').forEach(media => {
  const masquer = () => {
    const container = media.closest('[data-media-container]') || media;
    container.hidden = true;
  };
  media.addEventListener('error', masquer);
  if (media.tagName === 'IMG' && media.complete && !media.naturalWidth) masquer();
  media.querySelectorAll('source').forEach(source => source.addEventListener('error', masquer));
});
