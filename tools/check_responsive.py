"""QA navigateur isolée : copie SQLite, serveur éphémère, captures et interactions.

Dépendance de développement : pip install playwright ; Chrome local requis.
"""
from pathlib import Path
from contextlib import closing
import json
import os
os.environ["SECOURS_DEMO_MODE"] = "0"
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
output = root / 'docs' / 'verification'
output.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='secours-browser-') as temporary:
    database = Path(temporary) / 'preview.sqlite3'
    with closing(sqlite3.connect(root/'db.sqlite3')) as source, closing(sqlite3.connect(database)) as dest:
        source.backup(dest)
    env = dict(os.environ, SECOURS_DB_PATH=str(database))
    server = subprocess.Popen([sys.executable,'manage.py','runserver','127.0.0.1:8765','--noreload'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen('http://127.0.0.1:8765/', timeout=1).close()
                break
            except OSError:
                time.sleep(.25)
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',headless=True)
            page = browser.new_page()
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            report=[]
            for width in [360,768,1440]:
                page.set_viewport_size({'width':width,'height':900})
                for name,path in [('accueil','/'),('sos','/chat/'),('formation','/formation/'),('jeux','/jeu/')]:
                    page.goto('http://127.0.0.1:8765'+path)
                    page.wait_for_load_state('networkidle')
                    assert page.locator('h1').count()==1
                    assert page.locator('[aria-current="page"]:visible').count()==1
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'Débordement {name} {width}'
                    navigation=page.locator('.mobile-nav' if width==360 else '.desktop-nav')
                    assert navigation.is_visible()
                    assert navigation.locator('a').count()==4
                    page.screenshot(path=str(output/f'{name}-{width}.png'),full_page=True)
                    page.evaluate('window.scrollTo(0,document.body.scrollHeight)')
                    if width==360:
                        assert page.locator('.site-footer').bounding_box()['y']+page.locator('.site-footer').bounding_box()['height'] <= page.locator('.mobile-nav').bounding_box()['y']
                    report.append({'page':name,'largeur':width,'debordement':False,'navigation_active':True})
            # Les parties serveur sont verifiees dans check_phase3.py.
            # Navigation clavier et SOS accessible directement.
            page.goto('http://127.0.0.1:8765/')
            page.keyboard.press('Tab')
            assert page.locator('.skip-link').evaluate('(el)=>el===document.activeElement')
            page.keyboard.press('Enter')
            assert page.locator('#contenu').evaluate('(el)=>el===document.activeElement')
            page.emulate_media(reduced_motion='reduce')
            assert page.evaluate('matchMedia("(prefers-reduced-motion: reduce)").matches')
            assert not errors, errors
            browser.close()
            (output/'responsive.json').write_text(json.dumps({'ecrans':report,'erreurs_js':errors,'jeu':'catalogue accessible ; parties serveur dans check_phase3.py','clavier':'lien d’évitement et accès contenu OK'},ensure_ascii=False,indent=2),encoding='utf-8')
            print('12 vues sans débordement, navigation active et clavier vérifiés.')
    finally:
        server.terminate()
        server.wait(timeout=10)
