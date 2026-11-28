from django.core.exceptions import ValidationError


def graphe_scenario(scenario):
    noeuds=list(scenario.noeuds.prefetch_related('choix__suivant'))
    if not 2 <= len(noeuds) <= 100:
        raise ValidationError('Prévoyez de 2 à 100 étapes, avec au moins une décision et un bilan.')
    graphe={}
    for n in noeuds:
        n.full_clean()
        choix=list(n.choix.all())
        if choix and len(choix)<2:
            raise ValidationError('Chaque décision propose au moins deux choix.')
        if choix and not any(c.pertinent for c in choix):
            raise ValidationError('Indiquez au moins un choix cohérent pour chaque décision.')
        if not choix and not n.bilan.strip():
            raise ValidationError('Une étape finale doit contenir un bilan.')
        for c in choix:
            c.full_clean()
            if c.suivant.scenario_id != scenario.pk:
                raise ValidationError('Les transitions doivent rester dans le même scénario.')
        graphe[str(n.pk)]={'titre':n.titre,'contexte':n.contexte,'bilan':n.bilan,
            'choix':[{'texte':c.texte,'consequence':c.consequence,'explication':c.explication,
                      'correct':c.pertinent,'suivant':str(c.suivant_id)} for c in choix]}
    depart=str(noeuds[0].pk)
    visites=set()
    def explorer(cle, chemin):
        if cle in chemin:
            raise ValidationError('Une boucle empêche de garantir la fin du scénario.')
        if cle in visites:
            return
        visites.add(cle)
        for choix in graphe[cle]['choix']:
            explorer(choix['suivant'], chemin | {cle})
    explorer(depart,set())
    if len(visites)!=len(graphe) or not graphe[depart]['choix']:
        raise ValidationError('Toutes les étapes doivent être accessibles depuis une décision de départ.')
    return {'depart':depart,'noeuds':graphe}
