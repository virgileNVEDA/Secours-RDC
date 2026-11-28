"""QA jeux sur copie temporaire, avec contenus non cliniques et comptes de test."""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import io
import json
import os
os.environ["SECOURS_DEMO_MODE"] = "0"
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root))
output=root/'docs'/'verification-phase-3'
output.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='secours-jeux-') as temporary:
    database=Path(temporary)/'preview.sqlite3'
    with closing(sqlite3.connect(root/'db.sqlite3')) as source,closing(sqlite3.connect(database)) as destination:
        source.backup(destination)
    os.environ.update(SECOURS_DB_PATH=str(database),SECOURS_CONTENT_PATH=str(Path(temporary)/'private_content'))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE','secours_rdc.settings')
    import django
    django.setup()
    from django.contrib.auth.models import User, Group
    from django.core.management import call_command
    from django.db import connections
    from core.models import NiveauFormation, ScenarioJeu, PartieJeu
    from core.services.editorial import transition
    from core.services.jeux import demarrer, agir
    call_command('init_content_roles',stdout=io.StringIO())
    call_command('seed_demo',stdout=io.StringIO())
    call_command('seed_scenario_demo',stdout=io.StringIO())
    mot_de_passe=secrets.token_urlsafe(24)
    suffixe=secrets.token_hex(4)
    acteurs=[]
    for role in ['Rédaction','Revue','Publication']:
        user=User.objects.create_user(f'qa-jeux-{len(acteurs)}-{suffixe}',password=mot_de_passe,is_staff=True)
        user.groups.add(Group.objects.get(name=f'Secours RDC — {role}'))
        acteurs.append(user)
    auteur,relecteur,publieur=acteurs
    # Réutiliser les questions de prise en main dans la copie. Aucun contenu
    # médical n'est publié et aucune question éditoriale n'est dupliquée.
    niveau=NiveauFormation.objects.filter(demonstration=True).first()
    niveau.demonstration=False
    niveau.auteur=auteur
    niveau.save()
    quiz=niveau.etapes.get(type_etape='quiz')
    for q in quiz.questions.all():
        q.autorise_jeux=True
        q.save()
    quiz.refresh_from_db()
    quiz.auteur=auteur
    quiz.save()
    for objet in [quiz,niveau]:
        for cible,acteur in [('revue',auteur),('approuve',relecteur),('publie',publieur)]:
            transition(objet,cible,acteur)
    questions=list(quiz.questions.order_by('pk'))
    scenario=ScenarioJeu.objects.get(demonstration=True)
    # Doubles soumissions réellement simultanées, avec SQLite fichier (le
    # verrouillage SQLite en mémoire des TestCase n'a pas le même comportement).
    concurrence=demarrer('qa-concurrence',uuid.uuid4(),'quiz',etape_id=quiz.pk)
    concurrence_id=concurrence.pk
    connections.close_all()
    def soumettre():
        try:
            agir(concurrence_id,'repondre',0,0)
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(soumettre) for _ in range(2)]
        for future in futures:
            future.result(timeout=15)
    assert PartieJeu.objects.get(pk=concurrence_id).reponses.count()==1
    connections.close_all()
    env=dict(os.environ)
    serveur=subprocess.Popen([sys.executable,'manage.py','runserver','127.0.0.1:8767','--noreload'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen('http://127.0.0.1:8767/jeu/',timeout=1).close()
                break
            except OSError:
                time.sleep(.25)
        rapport=[]
        erreurs=[]
        ancien_url=None
        with sync_playwright() as p:
            navigateur=p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',headless=True)
            for largeur in [360,768,1440]:
                contexte=navigateur.new_context(viewport={'width':largeur,'height':900})
                page=contexte.new_page()
                page.on('pageerror',lambda erreur:erreurs.append(str(erreur)))
                def capture(nom):
                    page.wait_for_load_state('networkidle')
                    assert page.locator('h1').count()==1
                    assert page.locator('[aria-current="page"]:visible').count()==1
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'Débordement {nom} {largeur}'
                    assert page.locator('img').count()==0
                    page.screenshot(path=str(output/f'{nom}-{largeur}.png'),full_page=True)
                    page.evaluate('scrollTo(0,document.body.scrollHeight)')
                    if largeur==360:
                        footer=page.locator('.site-footer').bounding_box()
                        assert footer['y']+footer['height']<=page.locator('.mobile-nav').bounding_box()['y']
                    rapport.append({'vue':nom,'largeur':largeur,'debordement':False})
                page.goto('http://127.0.0.1:8767/jeu/')
                page.keyboard.press('Tab')
                assert page.locator('.skip-link').evaluate('(el)=>el===document.activeElement')
                page.keyboard.press('Enter')
                assert page.locator('main').evaluate('(el)=>el===document.activeElement')
                capture('catalogue')
                page.goto(f'http://127.0.0.1:8767/jeu/quiz/{quiz.pk}/')
                capture('regles')
                page.get_by_role('button',name='Démarrer').click()
                capture('question')
                # Navigation native du groupe radio au clavier.
                radios=page.locator('input[name="choix"]')
                radios.first.focus()
                page.keyboard.press('Space')
                page.keyboard.press('ArrowDown')
                assert radios.nth(1).is_checked()
                page.get_by_role('button',name='Valider mon choix').click()
                assert 'À revoir' in page.locator('h1').inner_text()
                capture('correction')
                page.reload()
                assert 'À revoir' in page.locator('h1').inner_text()
                assert page.locator('#game-clock').count()==0
                page.get_by_role('button',name='Continuer').click()
                for question in questions[1:]:
                    page.locator('input[name="choix"]').nth(question.bonne_reponse).check()
                    page.get_by_role('button',name='Valider mon choix').click()
                    page.get_by_role('button',name='Continuer').click()
                assert '66 %' in page.locator('main').inner_text()
                assert '1 choix à revoir' in page.locator('main').inner_text()
                ancien_url=page.url
                capture('bilan')
                page.reload()
                assert '66 %' in page.locator('main').inner_text()
                # Le chronomètre ne démarre que par POST ; la correction le suspend.
                page.goto('http://127.0.0.1:8767/jeu/chrono/')
                page.get_by_role('button',name='Démarrer').click()
                assert page.locator('#game-clock').is_visible()
                capture('chronometre')
                page.locator('input[name="choix"]').first.check()
                page.get_by_role('button',name='Valider mon choix').click()
                assert page.locator('#game-clock').count()==0
                page.get_by_role('button',name='Continuer').click()
                identifiant=str(uuid.UUID(page.url.strip('/').split('/')[-1]))
                # Simuler le passage du temps sur la copie, pas sur l'horloge du
                # navigateur : le prochain affichage doit déclencher la fin serveur.
                code="from core.models import PartieJeu; from django.utils import timezone; from datetime import timedelta; PartieJeu.objects.filter(pk='"+identifiant+"').update(echeance=timezone.now()-timedelta(seconds=1))"
                subprocess.run([sys.executable,'manage.py','shell','-c',code],cwd=root,env=env,check=True,stdout=subprocess.DEVNULL)
                page.reload()
                page.get_by_role('heading',name='Le bilan de votre partie').wait_for()
                assert 'temps écoulé' in page.locator('main').inner_text().casefold()
                capture('expiration')
                # Aucun visiteur anonyme n'accède à la démonstration privée.
                assert page.goto(f'http://127.0.0.1:8767/jeu/scenario/{scenario.pk}/apercu/').status==404
                page.goto('http://127.0.0.1:8767/admin/login/')
                page.get_by_label('Nom d’utilisateur').fill(auteur.username)
                page.get_by_label('Mot de passe').fill(mot_de_passe)
                page.get_by_role('button',name='Connexion').click()
                page.goto(f'http://127.0.0.1:8767/jeu/scenario/{scenario.pk}/apercu/')
                page.get_by_role('button',name='Démarrer l’aperçu privé').click()
                capture('scenario')
                page.locator('input[name="choix"]').first.check()
                page.get_by_role('button',name='Valider mon choix').click()
                assert 'Conséquence pédagogique' in page.locator('main').inner_text()
                page.get_by_role('button',name='Continuer').click()
                page.locator('input[name="choix"]').nth(1).check()
                page.get_by_role('button',name='Valider mon choix').click()
                page.get_by_role('button',name='Continuer').click()
                assert '50 %' in page.locator('main').inner_text()
                capture('bilan-scenario')
                contexte.close()
            nouvelle=navigateur.new_context()
            page=nouvelle.new_page()
            assert page.goto(ancien_url).status==404
            page.goto('http://127.0.0.1:8767/jeu/')
            assert 'Aucune partie enregistrée' in page.locator('main').inner_text()
            navigateur.close()
        assert not erreurs,erreurs
        (output/'rapport.json').write_text(json.dumps({'vues':rapport,'erreurs_js':erreurs,
            'clavier':'lien d’évitement et choix radio par espace/flèche vérifiés',
            'quiz':'correction persistée, bilan à 66 %, une erreur à revoir',
            'chrono':'démarrage explicite, correction sans horloge, échéance serveur simulée puis expiration réelle',
            'scenario':'aperçu privé, deux décisions, conséquences et bilan à 50 %',
            'concurrence':'deux soumissions simultanées sur SQLite fichier : une seule réponse',
            'isolation':'autre session refusée ; aucun historique hérité',
            'donnees':'copie temporaire, médias absents, aucune publication réelle'},ensure_ascii=False,indent=2),encoding='utf-8')
        print(f'{len(rapport)} vues, clavier, scores, expiration, scénario et doubles POST simultanés vérifiés.')
    finally:
        serveur.terminate()
        serveur.wait(timeout=10)
        connections.close_all()
