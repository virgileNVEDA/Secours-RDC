"""Parcours navigateur en brouillon, puis mode normal, sur copie SQLite."""
from contextlib import closing
from pathlib import Path
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent.parent
output = root / 'docs' / 'verification-demo'
output.mkdir(exist_ok=True)
base = 'http://127.0.0.1:8768'


def serveur(database, demo):
    env = dict(os.environ, SECOURS_DB_PATH=str(database), SECOURS_DEMO_MODE=str(demo), DJANGO_DEBUG='1')
    process = subprocess.Popen([sys.executable, 'manage.py', 'runserver', '127.0.0.1:8768', '--noreload'],
        cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(60):
        try:
            urllib.request.urlopen(base, timeout=1).close()
            return process
        except OSError:
            time.sleep(.25)
    process.terminate()
    process.wait(timeout=10)
    raise RuntimeError('Le serveur de vérification ne démarre pas.')


def contenus(database):
    with closing(sqlite3.connect(database)) as connexion:
        return {table: connexion.execute(f'SELECT * FROM {table} ORDER BY id').fetchall()
                for table in ['core_niveauformation', 'core_etapeniveau', 'core_questionquiz',
                              'core_sectionlecon', 'core_scenariojeu', 'core_noeudscenario', 'core_choixscenario']}


with tempfile.TemporaryDirectory(prefix='secours-demo-') as dossier:
    database = Path(dossier) / 'test.sqlite3'
    with closing(sqlite3.connect(root / 'db.sqlite3')) as source, closing(sqlite3.connect(database)) as cible:
        source.backup(cible)
    reference = contenus(database)
    with closing(sqlite3.connect(database)) as connexion:
        niveau = connexion.execute('SELECT id FROM core_niveauformation WHERE demonstration=1').fetchone()[0]
        lecon = connexion.execute("SELECT id FROM core_etapeniveau WHERE niveau_id=? AND type_etape='lecon'", [niveau]).fetchone()[0]
        quiz = connexion.execute("SELECT id FROM core_etapeniveau WHERE niveau_id=? AND type_etape='quiz'", [niveau]).fetchone()[0]
        questions = connexion.execute('SELECT id,bonne_reponse FROM core_questionquiz WHERE etape_id=? ORDER BY id', [quiz]).fetchall()
        scenario = connexion.execute('SELECT id FROM core_scenariojeu WHERE demonstration=1').fetchone()[0]
    bilan = []
    process = serveur(database, 1)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', headless=True)
            for width in [360, 1440]:
                context = browser.new_context(viewport={'width': width, 'height': 900})
                page = context.new_page()
                erreurs = []
                page.on('pageerror', lambda erreur: erreurs.append(str(erreur)))

                def verifier(nom):
                    assert page.locator('.demo-banner').is_visible()
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), nom
                    assert page.locator('[aria-current="page"]:visible').count() == 1
                    assert page.locator('img').evaluate_all('(images)=>images.every(i=>i.complete && i.naturalWidth>0)')
                    page.screenshot(path=str(output / f'{nom}-{width}.png'), full_page=True)
                    bilan.append({'ecran': nom, 'largeur': width, 'debordement': False})

                page.goto(base)
                verifier('accueil')
                page.keyboard.press('Tab')
                assert page.locator('.skip-link').evaluate('(el)=>el===document.activeElement')
                page.locator(f'a[href="/formation/niveau/{niveau}/"]').click()
                verifier('programme')
                page.locator(f'a[href="/formation/etape/{lecon}/"]').first.click()
                verifier('lecon')
                page.locator('form button[type=submit]').click()
                assert page.url.endswith(f'/formation/etape/{quiz}/')
                verifier('quiz')
                for identifiant, bonne in questions:
                    page.locator(f'input[name="question_{identifiant}"][value="{bonne}"]').check()
                page.get_by_role('button', name='Corriger mes réponses').click()
                verifier('correction')
                page.goto(base + f'/formation/niveau/{niveau}/')
                assert '100 %' in page.locator('main').inner_text()
                verifier('progression')
                page.goto(base + '/jeu/')
                page.locator(f'a[href="/jeu/scenario/{scenario}/"]').click()
                verifier('scenario-regles')
                page.locator('form button[type=submit]').click()
                page.wait_for_url('**/jeu/partie/**')
                partie_url = page.url
                for numero in range(2):
                    page.locator('input[name=choix][value="0"]').check()
                    page.locator('form button[type=submit]').first.click()
                    expect(page.locator('main')).to_contain_text('Temps de lecture libre')
                    page.get_by_role('button', name='Continuer', exact=False).click()
                    expect(page.locator('input[name=numero]').first).to_have_value(str(numero+1)) if numero == 0 else expect(page.locator('h1')).to_have_text('Le bilan de votre partie')
                verifier('scenario-resultat')
                assert '100 %' in page.locator('main').inner_text()
                assert not erreurs, erreurs
                context.close()
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
    process = serveur(database, 0)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', headless=True)
            page = browser.new_page()
            page.goto(base)
            assert page.locator('.demo-banner').count() == 0
            for chemin in [f'/formation/niveau/{niveau}/', f'/formation/etape/{lecon}/',
                           f'/jeu/scenario/{scenario}/', f'/jeu/quiz/{quiz}/']:
                assert page.goto(base + chemin).status == 404
            page.goto(base + '/formation/?SECOURS_DEMO_MODE=1')
            assert page.locator(f'a[href="/formation/niveau/{niveau}/"]').count() == 0
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
    assert contenus(database) == reference, 'Les contenus éditoriaux ont changé.'
    (output / 'rapport.json').write_text(json.dumps({'ecrans': bilan, 'mode_normal': 'brouillons inaccessibles, URL sans effet',
        'contenus_editoriaux': 'tous inchangés', 'support': 'Chrome local automatisé, sans appareil physique'}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(bilan)} écrans vérifiés ; parcours complet et retour au mode normal ; contenus inchangés.')
