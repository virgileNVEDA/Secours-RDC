# Installation, configuration et sécurité

## Prérequis

- Python 3.12 recommandé
- pip et un environnement virtuel
- SQLite pour le prototype et les tests
- Ollama uniquement si l'assistant local doit générer des réponses

## Installation locale

```bash
git clone https://github.com/virgileNVEDA/Secours-RDC.git
cd Secours-RDC
python -m venv .venv
# Windows : .venv\Scripts\activate
# Linux/macOS : source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Sous Windows, copier manuellement `.env.example` vers `.env` si la commande `cp` n'existe pas. Charger ensuite les variables du fichier dans le terminal ou utiliser un outil local de gestion d'environnement : Django ne lit pas automatiquement le fichier `.env`.

Pour le développement local, garder `DJANGO_DEBUG=1` et remplacer `DJANGO_SECRET_KEY` par une clé aléatoire privée.

```bash
python manage.py check
python manage.py migrate
python manage.py init_content_roles
python manage.py seed_data
python manage.py seed_academie
python manage.py seed_catalogue_complet
python manage.py test core
python manage.py runserver
```

Les commandes de catalogue sont prévues pour être relancées sans dupliquer les parcours. Examiner les contenus en brouillon avant toute revue et publication.

## Configuration de production

- Définir impérativement `DJANGO_DEBUG=0`.
- Définir une valeur longue, aléatoire et confidentielle pour `DJANGO_SECRET_KEY`.
- Renseigner `DJANGO_ALLOWED_HOSTS` avec les noms d'hôtes exacts, séparés par des virgules, sans schéma.
- Renseigner `DJANGO_CSRF_TRUSTED_ORIGINS` avec les origines HTTPS exactes, séparées par des virgules.
- Vérifier que le proxy transmet `X-Forwarded-Proto: https` avant de conserver `DJANGO_SECURE_SSL_REDIRECT=1`.
- Conserver les fichiers pédagogiques dans un stockage privé persistant distinct du répertoire public `media/`.
- Configurer des sauvegardes régulières et tester leur restauration.
- Ne jamais versionner `.env`, les clés, la base de données ou les sauvegardes.

Le projet utilise encore SQLite dans ses paramètres par défaut. La migration vers PostgreSQL, le stockage média durable, la collecte des fichiers statiques et la configuration du fournisseur d'hébergement doivent être préparés et testés séparément avant une mise en production. Aucun déploiement n'est déclenché par ce guide.

## Vérifications automatisées

Le workflow GitHub Actions exécute `manage.py check`, vérifie l'absence de migrations oubliées et lance les tests de l'application `core` à chaque push et pull request vers `main`.

## Fonctions optionnelles

- L'analyse et la génération IA nécessitent un serveur Ollama joignable à `OLLAMA_URL` et les modèles configurés.
- La transcription audio utilise `faster-whisper`, qui n'est pas installé par les dépendances minimales. Son installation ajoute des dépendances lourdes et doit être faite uniquement sur un serveur adapté.

## Limites pédagogiques et médicales

Les textes de premiers secours restent des contenus de sensibilisation en attente de revue spécialisée. Ils ne remplacent pas les services d'urgence, un professionnel de santé, une formation pratique ni les protocoles locaux validés. Les coordonnées et disponibilités des structures de santé doivent être vérifiées avant diffusion.
