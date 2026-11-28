# Secours RDC — Prototype Django + IA locale (Ollama)

Plateforme numerique de vulgarisation des gestes de premiers secours en RDC.
Assistant IA vocal + visuel : l'utilisateur decrit une urgence a l'oral ou
photographie une blessure, et recoit des consignes simples, en francais
( Lingala / Swahili : a venir ).

## Parcours utilisateur (entonnoir)
1. Jeu social **"60 secondes pour sauver une vie"** (`/jeu/`) -> score
2. Le jeu propose de visiter le site (`/`) : Formation, Urgence SOS, Challenge
3. Le site propose d'**installer l'application** (`/installation/`) : PWA
   ( aucune installation native necessaire pour le prototype )

## Installation (5 minutes)
```bash
python -m venv venv
# Windows : venv\Scripts\activate
# Linux/Mac :
source venv/bin/activate
pip install -r requirements.txt

# IA locale : installer Ollama ( https://ollama.com ) puis :
ollama pull llama3.1:8b
ollama pull llama3.2-vision:11b

python manage.py migrate
python manage.py seed_data
python manage.py runserver
```
Ouvrir : http://127.0.0.1:8000 — Admin : http://127.0.0.1:8000/admin

> Si `faster-whisper` n'est pas installe, la transcription vocale est ignoree
> et seul le texte / l'image fonctionnent. Voir `core/ollama_service.py`.

## Base de donnees
- **Prototype / concours** : **SQLite** (zero configuration, un seul fichier).
- **Production** : passer a **PostgreSQL + PostGIS** pour la recherche
  geographique des structures de sante (coordonnees deja prevues dans le modele).

## Structure
```
secours_rdc/          -> settings, urls
core/
  models.py           -> toute la base de donnees
  views.py            -> pages + API (/api/ask/, score-jeu, challenge...)
  ollama_service.py   -> pont Ollama (texte, vision, voix)
  management/commands/seed_data.py -> donnees de depart
templates/            -> vos pages + jeu.html, salubrite.html, installation.html
static/               -> manifest PWA + service worker + icones
```

## Ce qu'il reste a faire avant production (roadmap)
- Traduire les guides en Lingala / Kiswahili / Tshiluba / Kikongo
- Faire valider le contenu medical par la Croix-Rouge RDC / MINSANTE
- Comptes utilisateurs + sauvegarde de la progression par personne
- Modération des photos du challenge
- Notifications / app native ( Capacitor ou React Native ) si besoin
- Tests, HTTPS, sauvegardes PostgreSQL
