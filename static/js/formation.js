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


// ============================================================================
// MODIFICATION DE VIRGILE — recherche et filtres du catalogue de formations
// ============================================================================
(() => {
    "use strict";

    const searchInput = document.getElementById("formation-search");
    const domainFilter = document.getElementById("formation-domain");
    const difficultyFilter = document.getElementById("formation-level");

    // Ce script est également chargé dans le lecteur : sortir si le catalogue
    // n'est pas présent sur la page courante.
    if (!searchInput || !domainFilter || !difficultyFilter) {
        return;
    }

    const courseCards = Array.from(
        document.querySelectorAll("[data-course-card]")
    );
    const domainSections = Array.from(
        document.querySelectorAll("[data-domain-section]")
    );
    const emptyMessage = document.getElementById("formation-empty");

    function filterCourses() {
        const searchTerm = searchInput.value.trim().toLocaleLowerCase("fr");
        let visibleCourses = 0;

        courseCards.forEach((card) => {
            const matchesSearch = (
                !searchTerm || card.dataset.title.includes(searchTerm)
            );
            const matchesDomain = (
                domainFilter.value === "all"
                || card.dataset.domain === domainFilter.value
            );
            const matchesDifficulty = (
                difficultyFilter.value === "all"
                || card.dataset.difficulty === difficultyFilter.value
            );
            const isVisible = (
                matchesSearch && matchesDomain && matchesDifficulty
            );

            card.hidden = !isVisible;
            if (isVisible) visibleCourses += 1;
        });

        domainSections.forEach((section) => {
            const hasVisibleCard = section.querySelector(
                "[data-course-card]:not([hidden])"
            );
            section.hidden = !hasVisibleCard;
        });

        if (emptyMessage) {
            emptyMessage.hidden = visibleCourses !== 0;
        }
    }

    searchInput.addEventListener("input", filterCourses);
    domainFilter.addEventListener("change", filterCourses);
    difficultyFilter.addEventListener("change", filterCourses);
})();
