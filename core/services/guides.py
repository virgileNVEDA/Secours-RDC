import unicodedata
from core.models import CategorieUrgence

def normaliser(texte):
    return ''.join(c for c in unicodedata.normalize('NFKD', texte.casefold())
                   if not unicodedata.combining(c))

def _trouver_guides(texte):
    texte = normaliser(texte or '')
    candidats = []
    for cat in CategorieUrgence.objects.prefetch_related('guides').order_by('pk'):
        score = sum(bool(m.strip()) and normaliser(m.strip()) in texte
                    for m in cat.mots_cles.split(','))
        guides = [g for g in cat.guides.all() if g.actif and g.etapes]
        if score and guides:
            candidats.append((score, cat, guides))
    if not candidats:
        return None, []
    _, categorie, guides = max(candidats, key=lambda c: c[0])
    return categorie, guides
