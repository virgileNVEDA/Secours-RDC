import unicodedata
from core.models import CategorieUrgence
from core.services.content_i18n import appliquer_traduction_complete

def normaliser(texte):
    return ''.join(c for c in unicodedata.normalize('NFKD', texte.casefold())
                   if not unicodedata.combining(c))

def _trouver_guides(texte, langue='fr'):
    texte = normaliser(texte or '')
    candidats = []
    for cat in CategorieUrgence.objects.prefetch_related('guides').order_by('pk'):
        if langue != 'fr':
            appliquer_traduction_complete(cat, langue, ('nom', 'mots_cles'))
        score = sum(bool(m.strip()) and normaliser(m.strip()) in texte
                    for m in cat.mots_cles.split(','))
        disponibles = [g for g in cat.guides.select_related('langue').all() if g.actif and g.etapes]
        guides = [g for g in disponibles if g.langue and g.langue.code == langue] if langue != 'fr' else [g for g in disponibles if not g.langue or g.langue.code == 'fr']
        if langue != 'fr' and not guides:
            guides = [g for g in disponibles if not g.langue or g.langue.code == 'fr']
            for guide in guides:
                appliquer_traduction_complete(guide, langue, ('titre', 'etapes', 'signes_alerte'))
        if score and guides:
            candidats.append((score, cat, guides))
    if not candidats and langue != 'fr':
        return _trouver_guides(texte, 'fr')
    if not candidats:
        return None, []
    _, categorie, guides = max(candidats, key=lambda c: c[0])
    return categorie, guides
