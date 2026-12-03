import uuid
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods
from django.views.decorators.cache import never_cache
from .models import PartieJeu, ScenarioJeu, NiveauFormation
from .services.formation import identite
from .services.demo import contenu_visible
from .services.jeux import banque, demarrer, agir, FINALES, temps_restant, sources_valides, scenario_public
from .services.content_i18n import langue_active, appliquer_traduction_complete


def peut_previsualiser(request, scenario):
    return request.user.is_active and request.user.is_staff and request.user.has_perm('core.view_scenariojeu')


@require_GET
@never_cache
def jeu(request):
    demo=contenu_visible(request)
    questions=banque(demo=demo)
    themes={q.etape_id:q.etape for q in questions}
    langue=langue_active(request)
    for theme in themes.values():
        appliquer_traduction_complete(theme.niveau, langue, ('titre', 'description'))
        appliquer_traduction_complete(theme, langue, ('titre', 'contenu', 'objectifs', 'points_cles'))
    candidats=ScenarioJeu.objects.all() if demo else ScenarioJeu.objects.filter(statut='publie',demonstration=False)
    scenarios=[s for s in candidats.select_related('formation') if scenario_public(s, demo=demo)]
    for scenario in scenarios:
        appliquer_traduction_complete(scenario, langue, ('titre', 'description'))
    parties=PartieJeu.objects.filter(session_id=identite(request),apercu=False).order_by('-cree_le')[:8]
    apercus=ScenarioJeu.objects.filter(demonstration=True) if request.user.is_active and request.user.is_staff and request.user.has_perm('core.view_scenariojeu') else []
    return render(request,'jeu.html',{'nb_questions':len(questions),'themes':list(themes.values()),'scenarios':scenarios,'parties':parties,'apercus':apercus})


@require_http_methods(['GET','POST'])
@never_cache
def lancement(request, mode, pk=None, apercu=False):
    if mode not in ['chrono','quiz','scenario']:
        raise Http404
    langue=langue_active(request)
    scenario=None
    theme=None
    if mode=='scenario':
        scenario=get_object_or_404(ScenarioJeu,pk=pk)
        if not (peut_previsualiser(request,scenario) if apercu else scenario_public(scenario, demo=contenu_visible(request))):
            raise Http404
        appliquer_traduction_complete(scenario, langue, ('titre', 'description'))
        titre=scenario.titre
    else:
        questions=banque(demo=contenu_visible(request))
        if mode=='quiz':
            questions=[q for q in questions if q.etape_id==pk]
            theme=questions[0].etape if questions else None
            if theme:
                appliquer_traduction_complete(theme.niveau, langue, ('titre', 'description'))
                appliquer_traduction_complete(theme, langue, ('titre', 'contenu', 'objectifs', 'points_cles'))
        if not questions:
            raise Http404
        titre='60 secondes pour sauver une vie' if mode=='chrono' else theme.titre
    erreur=''
    if request.method=='POST':
        try:
            jeton=uuid.UUID(request.POST.get('jeton',''))
            partie=demarrer(identite(request),jeton,mode,etape_id=pk,scenario=scenario,apercu=apercu,demo=contenu_visible(request),langue=langue)
            return redirect('partie_jeu',pk=partie.pk)
        except (ValidationError,ValueError,TypeError) as exc:
            erreur=' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Identifiant de lancement invalide.'
    return render(request,'jeux/lancement.html',{'mode':mode,'titre':titre,'scenario':scenario,'theme':theme,'apercu':apercu,'jeton':uuid.uuid4(),'erreur':erreur},status=400 if erreur else 200)


@require_http_methods(['GET','POST'])
@never_cache
def partie(request, pk):
    p=get_object_or_404(PartieJeu.objects.select_related('scenario__formation'),pk=pk,session_id=identite(request))
    if p.apercu and (not p.scenario_id or not peut_previsualiser(request,p.scenario)):
        raise Http404
    erreur=''
    if request.method=='POST':
        try:
            numero=int(request.POST.get('numero','-1'))
            choix=int(request.POST.get('choix','-1'))
            agir(p.pk,request.POST.get('action',''),numero,choix,demo=contenu_visible(request))
            return redirect('partie_jeu',pk=p.pk)
        except (ValueError,ValidationError) as exc:
            erreur=' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Choix invalide.'
    valide=sources_valides(p,demo=contenu_visible(request))
    contexte={'partie':p,'erreur':erreur,'apercu':p.apercu,'sources_valides':valide,'langue_partie':p.instantane.get('langue','fr'),'traduction_disponible':p.instantane.get('traduction_disponible',False)}
    if p.statut in FINALES:
        reponses=list(p.reponses.all())
        contexte.update(reponses=reponses if valide else [],bonnes=sum(r.correct for r in reponses),
            erreurs=sum(not r.correct for r in reponses),
            total=len(p.instantane['questions']) if p.mode!='scenario' else len(reponses),
            non_repondues=len(p.instantane['questions'])-len(reponses) if p.mode!='scenario' else 0)
        if valide:
            ids={q['formation_id'] for q in p.instantane.get('questions',[])}
            if p.scenario_id and p.scenario.formation_id:
                ids.add(p.scenario.formation_id)
            filtres = {} if contenu_visible(request) else {'statut': 'publie'}
            contexte['formations']=NiveauFormation.objects.filter(pk__in=ids,**filtres)
            if p.mode=='scenario':
                contexte['bilan_scenario']=p.instantane['graphe']['noeuds'][p.noeud_courant]['bilan']
        return render(request,'jeux/resultat.html',contexte)
    if not valide:
        return render(request,'jeux/retire.html',contexte)
    if p.statut=='correction':
        contexte['reponse']=p.reponses.get(numero=p.position)
        contexte['traduction_disponible']=contexte['reponse'].correction.get('traduction_disponible',False)
    elif p.mode=='scenario':
        noeud=p.instantane['graphe']['noeuds'][p.noeud_courant]
        contexte.update(question=noeud['contexte'],options=[c['texte'] for c in noeud['choix']],titre=noeud['titre'])
    else:
        q=p.instantane['questions'][p.position]
        contexte.update(question=q['question'],options=q['options'],titre=f'Question {p.position+1} sur {len(p.instantane["questions"])}',traduction_disponible=q.get('traduction_disponible',False))
    contexte['reste_ms']=temps_restant(p)
    contexte['reste_secondes']=(contexte['reste_ms']+999)//1000
    return render(request,'jeux/partie.html',contexte,status=400 if erreur else 200)
