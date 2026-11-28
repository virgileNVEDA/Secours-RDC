"""Vérification Formation avec Chrome local, comptes et médias de test éphémères.

La démonstration est publiée uniquement dans une copie SQLite temporaire.
"""
from contextlib import closing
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
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
output = root / 'docs' / 'verification-phase-2'
output.mkdir(exist_ok=True)

with tempfile.TemporaryDirectory(prefix='secours-phase2-') as temporary:
    database = Path(temporary) / 'preview.sqlite3'
    with closing(sqlite3.connect(root/'db.sqlite3')) as source, closing(sqlite3.connect(database)) as dest:
        source.backup(dest)
    os.environ['SECOURS_DB_PATH'] = str(database)
    os.environ['SECOURS_CONTENT_PATH'] = str(Path(temporary)/'illustrations')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE','secours_rdc.settings')
    import django
    django.setup()
    from django.contrib.auth.models import User, Group
    from django.core.files.base import ContentFile
    from django.db import connections
    from django.core.management import call_command
    from core.models import NiveauFormation, EtapeNiveau
    from core.services.editorial import transition
    call_command('seed_demo',stdout=io.StringIO())
    suffixe = secrets.token_hex(4)
    mot_de_passe = secrets.token_urlsafe(24)
    acteurs = []
    for role, groupe in [('redaction','Rédaction'), ('revue','Revue'), ('publication','Publication')]:
        user = User.objects.create_user(f'qa-{role}-{suffixe}', password=mot_de_passe, is_staff=True)
        user.groups.add(Group.objects.get(name=f'Secours RDC — {groupe}'))
        acteurs.append(user)
    auteur, relecteur, editeur = acteurs
    demo = NiveauFormation.objects.get(demonstration=True)
    lecon = demo.etapes.get(numero=1)
    quiz = demo.etapes.get(numero=2)
    # Illustration non clinique créée uniquement pour cette vérification.
    image = Image.new('RGB',(720,180),'#e7effa')
    dessin = ImageDraw.Draw(image)
    police = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    for index, texte in enumerate(['Accueil','SOS','Formation','Jeux']):
        x=12+index*177
        dessin.rounded_rectangle((x,40,x+160,140),radius=15,fill='#073b80')
        dessin.text((x+15,75),texte,font=police,fill='white')
    flux=io.BytesIO()
    image.save(flux,'PNG')
    section=lecon.sections.first()
    section.illustration.save('navigation-test.png',ContentFile(flux.getvalue()),save=False)
    section.illustration_alt='Les quatre destinations : Accueil, SOS, Formation et Jeux.'
    section.legende='Illustration de test non clinique : les quatre espaces du site.'
    section.save()
    for objet in [lecon,quiz,demo]:
        objet.refresh_from_db()
        objet.auteur=auteur
        objet.save()
        transition(objet,'revue',auteur)
        transition(objet,'approuve',relecteur)
        transition(objet,'publie',editeur)
    # Publier les seules métadonnées d'un niveau existant sur la copie pour
    # vérifier une carte du catalogue ; toutes ses leçons restent privées.
    prototype=NiveauFormation.objects.filter(numero=1,demonstration=False).first()
    if prototype and prototype.statut=='brouillon':
        prototype.auteur=auteur
        prototype.sources='docs/ETAT_INITIAL.md : métadonnées du prototype, sans validation clinique.'
        prototype.save()
        for cible,acteur in [('revue',auteur),('approuve',relecteur),('publie',editeur)]:
            transition(prototype,cible,acteur)
    questions=list(quiz.questions.order_by('pk'))
    prive=prototype.etapes.first() if prototype else None
    connections.close_all()
    env=dict(os.environ)
    serveur=subprocess.Popen([sys.executable,'manage.py','runserver','127.0.0.1:8766','--noreload'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen('http://127.0.0.1:8766/',timeout=1).close()
                break
            except OSError:
                time.sleep(.25)
        rapport=[]
        erreurs=[]
        with sync_playwright() as p:
            navigateur=p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',headless=True)
            for largeur in [360,768,1440]:
                contexte=navigateur.new_context(viewport={'width':largeur,'height':900})
                page=contexte.new_page()
                page.on('pageerror',lambda error:erreurs.append(str(error)))
                def capture(nom):
                    page.wait_for_load_state('networkidle')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),f'Débordement {nom} {largeur}'
                    assert page.locator('[aria-current="page"]:visible').count()==1
                    page.screenshot(path=str(output/f'{nom}-{largeur}.png'),full_page=True)
                    page.evaluate('scrollTo(0,document.body.scrollHeight)')
                    if largeur==360:
                        footer=page.locator('.site-footer').bounding_box()
                        assert footer['y']+footer['height'] <= page.locator('.mobile-nav').bounding_box()['y']
                    rapport.append({'vue':nom,'largeur':largeur,'debordement':False})
                page.goto('http://127.0.0.1:8766/formation/')
                capture('catalogue')
                page.goto('http://127.0.0.1:8766/formation/demonstration/')
                capture('demonstration')
                page.get_by_role('link',name='Voir le programme').click()
                capture('programme')
                page.get_by_role('link',name='Reprendre mon parcours').click()
                assert page.locator('video').count()==0
                illustration=page.get_by_alt_text(section.illustration_alt)
                illustration.scroll_into_view_if_needed()
                illustration.wait_for(state='visible')
                page.wait_for_function('(alt)=>Array.from(document.images).some(img=>img.alt===alt && img.complete && img.naturalWidth>0)',arg=section.illustration_alt)
                capture('lecon')
                page.get_by_role('button',name='J’ai terminé cette leçon').click()
                assert page.url.endswith(f'/formation/etape/{quiz.pk}/')
                capture('quiz')
                for question in questions:
                    page.locator(f'input[name="question_{question.pk}"][value="{1-question.bonne_reponse}"]').check()
                page.get_by_role('button',name='Corriger mes réponses').click()
                assert 'À reprendre' in page.locator('h1').inner_text()
                page.get_by_role('link',name='Recommencer',exact=True).click()
                for question in questions:
                    page.locator(f'input[name="question_{question.pk}"][value="{question.bonne_reponse}"]').check()
                page.get_by_role('button',name='Corriger mes réponses').click()
                assert '100 %' in page.locator('h1').inner_text()
                capture('correction')
                page.goto('http://127.0.0.1:8766/formation/demonstration/')
                page.reload()
                assert page.locator('#formation-progress').get_attribute('value')=='100'
                # Une illustration corrompue ou introuvable est retirée proprement.
                page.route('**/formation/media/image/**',lambda route:route.abort())
                page.goto(f'http://127.0.0.1:8766/formation/etape/{lecon.pk}/')
                page.wait_for_load_state('networkidle')
                assert page.get_by_alt_text(section.illustration_alt).is_hidden()
                page.unroute('**/formation/media/image/**')
                contexte.close()
            # Nouvelle session : aucun achèvement hérité de la précédente.
            contexte=navigateur.new_context()
            page=contexte.new_page()
            page.goto('http://127.0.0.1:8766/formation/demonstration/')
            assert page.locator('#formation-progress').get_attribute('value')=='0'
            if prive:
                assert page.goto(f'http://127.0.0.1:8766/formation/apercu/etape/{prive.pk}/').status==404
                page.goto('http://127.0.0.1:8766/admin/login/')
                page.get_by_label('Nom d’utilisateur').fill(auteur.username)
                page.get_by_label('Mot de passe').fill(mot_de_passe)
                page.get_by_role('button',name='Connexion').click()
                page.goto(f'http://127.0.0.1:8766/formation/apercu/etape/{prive.pk}/')
                assert 'Aperçu privé' in page.locator('main').inner_text()
                assert page.get_by_role('button',name='J’ai terminé cette leçon').count()==0
            navigateur.close()
        assert not erreurs,erreurs
        (output/'rapport.json').write_text(json.dumps({'vues':rapport,'erreurs_js':erreurs,'parcours':'leçon → quiz échoué → reprise → quiz réussi → progression persistée','medias':'illustration avec alt, média manquant masqué, vidéo absente sans bloc cassé','confidentialite':'nouvelle session isolée et aperçu réservé au compte autorisé','donnees':'copie temporaire ; aucune publication sur la base réelle'},ensure_ascii=False,indent=2),encoding='utf-8')
        print(f'{len(rapport)} vues vérifiées ; parcours complet, reprise, médias et aperçu privé OK.')
    finally:
        serveur.terminate()
        serveur.wait(timeout=10)
        connections.close_all()
