# Secours-RDC

Plateforme de sensibilisation, de prévention et d'apprentissage des premiers secours, avec une Académie de formation progressive.

## Académie de formation

Le catalogue est organisé en deux domaines :
- **Prévention des risques**
- **Premiers secours**

Il comprend 18 parcours pédagogiques. Chaque parcours comporte trois leçons et une évaluation. Les parcours 4 à 18 comprennent trois sections par leçon et trois questions d'évaluation. Les durées affichées sont indicatives.

### Initialiser le catalogue

Dans l'environnement Python du projet, après installation des dépendances et application des migrations :

```bash
python manage.py check
python manage.py migrate
python manage.py seed_academie
python manage.py seed_catalogue_complet
python manage.py test core.test_catalogue_complet
```

Les commandes de chargement peuvent être relancées. Elles sont conçues pour éviter les doublons et ne remplacent pas un parcours déjà soumis à la revue, approuvé ou publié. Les nouveaux contenus restent en brouillon jusqu'à leur revue éditoriale et leur validation par des professionnels compétents.


### Ressources pédagogiques et confidentialité

Les supports complémentaires sont rattachés aux leçons (et non aux évaluations). Les formats acceptés sont PDF, audio (MP3, WAV, OGG, M4A), vidéo (MP4, WebM), image (JPG, JPEG, PNG, WebP) et lien externe. Les fichiers sont stockés dans l'espace pédagogique privé ; leur diffusion vérifie le statut de publication de la leçon et de son parcours. Les brouillons restent réservés aux aperçus autorisés.

Les tests dédiés contrôlent la structure du catalogue, l'idempotence du chargement, la préservation des parcours publiés, la validation des ressources et le refus d'accès public aux supports de brouillon.

### Revue et publication

Le cycle éditorial est :
1. Brouillon
2. En revue
3. Approuvé en interne
4. Publié

Une approbation interne n'est pas une certification ni un agrément officiel. Les contenus relatifs à la santé et aux secours doivent être vérifiés, adaptés aux ressources et procédures d'urgence réellement disponibles en RDC, puis validés par des professionnels avant publication.

### Ressources pédagogiques

Les leçons peuvent recevoir des supports PDF, audio, vidéo, images et liens externes via l'administration. Les fichiers médias ne sont pas automatiquement fournis par les commandes de chargement : l'équipe éditoriale doit les ajouter et vérifier les droits d'utilisation, les formats et les transcriptions accessibles.

### Langues

Les langues de référence prévues dans les données sont le français, le lingala, le kiswahili, le tshiluba et le kikongo. La présence de ces langues dans la base ne signifie pas que les 18 parcours sont déjà traduits. Les contenus du catalogue sont actuellement rédigés en français.

## État de vérification

Les fichiers et commandes de l'Académie ont été ajoutés au dépôt. Les tests doivent encore être exécutés dans l'environnement Django du projet avant de considérer l'intégration comme vérifiée. Aucun déploiement Railway n'est effectué par ces modifications.

Pour les détails du catalogue, consulter [la documentation des formations](docs/CATALOGUE_FORMATIONS_SECOURS_RDC.md).


## Installation et configuration

Les dépendances minimales sont listées dans `requirements.txt`. Pour installer le projet, configurer les variables d'environnement, initialiser la base et lancer les vérifications, suivre le guide [Installation et sécurité](docs/INSTALLATION_ET_SECURITE.md).

Le projet utilise SQLite par défaut pour le prototype. La configuration PostgreSQL et le stockage persistant de production restent à préparer avant un déploiement réel.

## Qualité et intégration continue

Le workflow GitHub Actions `.github/workflows/django.yml` vérifie la configuration Django, détecte les migrations manquantes et exécute les tests de `core` sur Python 3.12. Le statut de cette vérification est consultable dans l'onglet **Actions** du dépôt.

Le service worker met uniquement en cache les ressources statiques publiques. Les pages dynamiques, API, sessions et médias pédagogiques privés ne sont pas mis en cache.


## Base de données et langues

SQLite est utilisé par défaut pour le développement et les tests. PostgreSQL est disponible par configuration via `SECOURS_DB_ENGINE=postgresql` et les variables `SECOURS_DB_*`. Le chargement des cinq libellés de langue (français, lingala, swahili, tshiluba, kikongo) se fait avec `python manage.py seed_langues`. Cette commande initialise les langues dans le référentiel ; elle ne constitue pas une traduction complète de l'interface ni des contenus médicaux.

Les instructions de connexion, migration des données, stockage persistant et sauvegardes sont décrites dans [le guide d'installation et de sécurité](docs/INSTALLATION_ET_SECURITE.md).
