"""Questions partagées, horloge et machine d'état contrôlées par le serveur."""
from datetime import timedelta
from copy import deepcopy
import hashlib
import json
import random
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from core.models import QuestionQuiz, PartieJeu, ReponseJeu
from .formation import disponible
from .scenarios import graphe_scenario
from core.services.content_i18n import appliquer_traduction_complete

FINALES={'terminee','expiree','arretee','annulee'}


def empreinte(donnees):
    return hashlib.sha256(json.dumps(donnees,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()


def banque(demo=False):
    questions=QuestionQuiz.objects.filter(etape__type_etape='quiz') if demo else QuestionQuiz.objects.filter(autorise_jeux=True,etape__statut='publie',
        etape__niveau__statut='publie',etape__niveau__demonstration=False,etape__type_etape='quiz')
    questions=questions.select_related('etape__niveau').prefetch_related('etape__questions','etape__sections').order_by('pk')
    resultat=[]
    for q in questions:
        try:
            q.full_clean()
        except ValidationError:
            continue
        if disponible(q.etape, demo=demo):
            resultat.append(q)
    return resultat


def question_snapshot(q, langue="fr"):
    donnees={'id':q.pk,'question':q.question,'options':q.options,'bonne_reponse':q.bonne_reponse,
        'explication':q.explication,'etape_id':q.etape_id,'formation_id':q.etape.niveau_id,
        'revision_etape':str(q.etape.modifie_le),'revision_formation':str(q.etape.niveau.modifie_le)}
    version=empreinte(donnees)
    appliquer_traduction_complete(q, langue, ("question", "options", "explication"))
    contenu={cle:getattr(q,cle) for cle in ("question", "options", "explication")}
    return {**donnees, **contenu, "version":version, "traduction_disponible": getattr(q, "_traduction_disponible", False)}


def scenario_snapshot(scenario):
    return {'graphe':graphe_scenario(scenario),'titre':scenario.titre,'description':scenario.description,
        'revision':str(scenario.modifie_le),'statut':scenario.statut,
        'formation_id':scenario.formation_id,
        'revision_formation':str(scenario.formation.modifie_le) if scenario.formation_id else ''}


def scenario_public(scenario, demo=False):
    if not demo and (scenario.statut!='publie' or scenario.demonstration or (scenario.formation_id and scenario.formation.statut!='publie')):
        return False
    try:
        graphe_scenario(scenario)
    except ValidationError:
        return False
    return True


def traduire_instantane_scenario(scenario, instantane, langue):
    if langue == "fr":
        instantane["langue"] = "fr"
        instantane["traduction_disponible"] = True
        return instantane
    from core.models import NoeudScenario
    from core.services.content_i18n import appliquer_traduction_complete
    source_titre, source_description = scenario.titre, scenario.description
    source_graphe = deepcopy(instantane["graphe"])
    appliquer_traduction_complete(scenario, langue, ("titre", "description"))
    instantane["titre"] = scenario.titre
    instantane["description"] = scenario.description
    complet = getattr(scenario, "_traduction_disponible", False)
    noeuds = {str(n.pk): n for n in scenario.noeuds.prefetch_related("choix__suivant")}
    for cle, donnees in instantane["graphe"]["noeuds"].items():
        noeud = noeuds.get(cle)
        if not noeud:
            complet = False
            continue
        appliquer_traduction_complete(noeud, langue, ("titre", "contexte", "bilan"))
        donnees["titre"] = noeud.titre
        donnees["contexte"] = noeud.contexte
        donnees["bilan"] = noeud.bilan
        complet = complet and getattr(noeud, "_traduction_disponible", False)
        choix = list(noeud.choix.all())
        for index, item in enumerate(donnees["choix"]):
            if index >= len(choix):
                complet = False
                continue
            appliquer_traduction_complete(choix[index], langue, ("texte", "consequence", "explication"))
            item["texte"] = choix[index].texte
            item["consequence"] = choix[index].consequence
            item["explication"] = choix[index].explication
            complet = complet and getattr(choix[index], "_traduction_disponible", False)
    if not complet:
        scenario.titre, scenario.description = source_titre, source_description
        instantane["titre"], instantane["description"] = source_titre, source_description
        instantane["graphe"] = source_graphe
    instantane["langue"] = langue
    instantane["traduction_disponible"] = complet
    return instantane


def sources_valides(partie, demo=False):
    if partie.instantane.get('demo_mode', False) != demo:
        return False
    if partie.mode=='scenario':
        if not partie.scenario_id:
            return False
        try:
            return (partie.apercu or scenario_public(partie.scenario, demo=demo)) and empreinte(scenario_snapshot(partie.scenario))==partie.instantane['version']
        except ValidationError:
            return False
    actuelles={q.pk:question_snapshot(q)['version'] for q in banque(demo=demo)}
    return all(actuelles.get(q['id'])==q['version'] for q in partie.instantane['questions'])


def demarrer(session_id, jeton, mode, etape_id=None, scenario=None, apercu=False, demo=False, langue='fr'):
    existante=PartieJeu.objects.filter(pk=jeton,session_id=session_id).first()
    if existante:
        return existante
    if mode=='scenario':
        if not scenario or (not apercu and not scenario_public(scenario, demo=demo)):
            raise ValidationError('Ce scénario est en préparation.')
        contenu=scenario_snapshot(scenario)
        instantane={**contenu,'version':empreinte(contenu)}
        instantane=traduire_instantane_scenario(scenario, instantane, langue)
        noeud=contenu['graphe']['depart']
    else:
        questions=[q for q in banque(demo=demo) if mode=='chrono' or q.etape_id==etape_id]
        if not questions:
            raise ValidationError('Aucune question publiée et autorisée n’est disponible.')
        if mode=='chrono':
            questions=random.SystemRandom().sample(questions,min(6,len(questions)))
        instantane={'questions':[question_snapshot(q, langue=langue) for q in questions], 'langue': langue}
        instantane['traduction_disponible'] = langue == 'fr' or all(q.get('traduction_disponible', False) for q in instantane['questions'])
        if langue != 'fr' and not instantane['traduction_disponible']:
            identifiants = {q['id'] for q in instantane['questions']}
            sources_fr = [q for q in banque(demo=demo) if q.pk in identifiants]
            instantane['questions'] = [question_snapshot(q, langue='fr') for q in sources_fr]
        noeud=''
    instantane['demo_mode'] = demo
    partie, _=PartieJeu.objects.get_or_create(pk=jeton,defaults={
        'session_id':session_id,'mode':mode,'etape_id':etape_id if mode=='quiz' else None,
        'scenario':scenario,'apercu':apercu,'instantane':instantane,'noeud_courant':noeud,
        'echeance':timezone.now()+timedelta(seconds=60) if mode=='chrono' else None})
    if partie.session_id!=session_id:
        raise ValidationError('Identifiant de partie indisponible.')
    return partie


def temps_restant(partie, maintenant=None):
    if partie.echeance:
        return max(0,int((partie.echeance-(maintenant or timezone.now())).total_seconds()*1000))
    return partie.reste_ms


def terminer(partie, statut):
    if partie.statut in FINALES:
        return
    total=len(partie.instantane['questions']) if partie.mode!='scenario' else partie.reponses.count()
    bonnes=partie.reponses.filter(correct=True).count()
    partie.score=bonnes*100//total if total else 0
    partie.statut=statut
    partie.terminee_le=timezone.now()
    partie.echeance=None


def verrouiller(pk):
    # SELECT FOR UPDATE seul n'a pas d'effet sur SQLite. Une écriture neutre
    # prend le verrou avant toute lecture pour sérialiser les doubles POST.
    PartieJeu.objects.filter(pk=pk).update(position=F('position'))
    return PartieJeu.objects.select_for_update(of=('self',)).select_related('scenario__formation').get(pk=pk)


@transaction.atomic
def agir(pk, action, numero=None, choix=None, demo=False):
    partie=verrouiller(pk)
    if partie.statut in FINALES:
        return partie
    if not sources_valides(partie, demo=demo):
        terminer(partie,'annulee')
        partie.save()
        return partie
    maintenant=timezone.now()
    if partie.mode=='chrono' and partie.echeance and maintenant>=partie.echeance:
        partie.reste_ms=0
        terminer(partie,'expiree')
    elif action=='arreter':
        partie.reste_ms=temps_restant(partie,maintenant)
        terminer(partie,'arretee')
    elif action=='expirer':
        # Une horloge cliente ou une requête anticipée ne décide pas la fin.
        pass
    elif action=='repondre':
        if numero is not None and partie.reponses.filter(numero=numero).exists():
            return partie
        if partie.statut!='en_cours' or numero!=partie.position:
            raise ValidationError('Cette question n’est pas celle de la partie en cours.')
        if partie.mode=='scenario':
            noeud=partie.instantane['graphe']['noeuds'][partie.noeud_courant]
            options=noeud['choix']
            if choix is None or not 0<=choix<len(options):
                raise ValidationError('Choisissez une proposition affichée.')
            c=options[choix]
            correction={'question':noeud['contexte'],'choisi':c['texte'],'explication':c['explication'],
                'consequence':c['consequence'],'suivant':c['suivant'],
                'attendu':' / '.join(o['texte'] for o in options if o['correct'])}
            correct=c['correct']
        else:
            q=partie.instantane['questions'][partie.position]
            if choix is None or not 0<=choix<len(q['options']):
                raise ValidationError('Choisissez une proposition affichée.')
            correct=choix==q['bonne_reponse']
            correction={'question':q['question'],'choisi':q['options'][choix],
                        'attendu':q['options'][q['bonne_reponse']],'explication':q['explication'],'traduction_disponible':q.get('traduction_disponible',False)}
        ReponseJeu.objects.create(partie=partie,numero=partie.position,choix=choix,correct=correct,correction=correction)
        partie.reste_ms=temps_restant(partie,maintenant)
        partie.echeance=None
        partie.statut='correction'
    elif action=='continuer':
        if partie.statut!='correction' or numero!=partie.position:
            # Un double clic après la reprise ne redémarre jamais l'horloge.
            return partie
        if partie.mode=='scenario':
            reponse=partie.reponses.get(numero=partie.position)
            partie.noeud_courant=reponse.correction['suivant']
            fin=not partie.instantane['graphe']['noeuds'][partie.noeud_courant]['choix']
        else:
            fin=partie.position+1>=len(partie.instantane['questions'])
        partie.position+=1
        if fin:
            terminer(partie,'terminee')
        else:
            partie.statut='en_cours'
            if partie.mode=='chrono':
                partie.echeance=maintenant+timedelta(milliseconds=partie.reste_ms)
    else:
        raise ValidationError('Action inconnue.')
    partie.save()
    return partie
