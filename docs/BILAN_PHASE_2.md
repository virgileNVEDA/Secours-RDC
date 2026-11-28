# Phase 2 — gestion des contenus et parcours Formation

Livraison locale du 19 novembre 2026. Aucun déploiement ni service acheté.

## Fonctions livrées

### Catalogue et progression

Les modèles historiques `NiveauFormation`, `EtapeNiveau`, `QuestionQuiz` et
`ProgressionUtilisateur` restent dans `core`, avec leurs identifiants et tables.
Une formation correspond à un niveau historique enrichi, sans duplication des données.

Deux domaines structurent le catalogue : **Prévention des risques** et
**Premiers secours**. Les métadonnées ajoutées comprennent difficulté, durée
indicative facultative, illustration et description alternative. Les cartes
affichent la progression enregistrée, le programme et une action Commencer/Reprendre
lorsqu’une étape est réellement accessible. Illustration absente : remplacement
explicite « Illustration à venir ». Domaine vide : « En préparation ».

Seules les formations publiées sont présentées au public. Leurs étapes non
publiées apparaissent comme des emplacements génériques, sans titre ni texte privé.
Les détails d’une formation ou étape non publiée renvoient 404, même par URL directe.
Une étape publiée mais verrouillée reste refusée en GET et POST (403).

La chaîne des prérequis du prototype reste ordonnée par numéros des niveaux et
étapes, y compris entre les deux domaines. Un niveau non publié conserve sa place
dans cette chaîne et ne permet pas de sauter un prérequis. La démonstration est
séparée de cette chaîne et possède sa propre progression.

La progression publique porte sur les formations publiées du parcours courant ;
leurs étapes prévues, même encore en préparation, constituent le dénominateur.
Les formations privées ne contribuent pas au compteur public. Une dépublication
retire donc temporairement un contenu du compteur, sans supprimer ses achèvements.
Ils sont retrouvés après republication. Les cookies et limites de session de la
phase 1 restent applicables ; aucun système de compte ou de fusion n’est ajouté.

### Lecteur pédagogique

- Objectifs d’apprentissage et points essentiels : une entrée par ligne.
- Sections ordonnées : titre, texte court, illustration facultative, alternative
  et légende. Le champ de texte historique reste conservé et peut encore être lu.
- Sommaire, navigation précédente/suivante, programme, accès au quiz déverrouillé
  et reprise de la première étape disponible non achevée.
- Après validation POST d’une leçon, redirection vers la prochaine étape disponible.
- Vidéo locale MP4/WebM facultative, sans lecture automatique ; description et
  transcription textuelle obligatoires à la validation éditoriale.
- Sources consultables ; textes échappés, sans exécution de HTML fourni par l’auteur.
- Médias manquants détectés côté serveur ; médias illisibles masqués par un petit
  script local. Le texte et la transcription restent disponibles.

Les quiz restent corrigés côté serveur, avec seuil configurable, explications,
meilleur score et réussite conservés. GET n’achève aucune leçon ; POST et CSRF
restent requis. Un contenu vide ou un texte d’attente ne devient jamais un acquis.

### Administration Django

L’administration existante demeure l’outil de rédaction. Formations et étapes
disposent de filtres, recherche, classement, regroupement des champs et aperçus privés.
Les sections et questions s’éditent directement dans l’étape, ou dans leurs listes
dédiées. Il faut enregistrer une nouvelle étape avant d’ajouter ses sections/questions.

La saisie des choix du quiz se fait avec **un choix par ligne** ; la bonne réponse
est numérotée à partir de **1** dans le formulaire. La conversion vers les indices
historiques commençant à zéro est effectuée côté serveur, sans réécrire les questions
existantes. Les explications restent associées à chaque question.

Les aperçus affichent le statut interne et ne permettent aucun achèvement ni POST.
Ils nécessitent un compte actif `is_staff` et la permission de consultation du modèle.
Les réponses d’aperçu ne sont pas mises en cache.

### Revue et publication

Les formations et étapes suivent des transitions explicites :

`Brouillon → En revue → Approuvé en interne → Publié`.

Les actions se trouvent dans les listes de l’administration. Le statut,
l’approbateur et les dates sont en lecture seule dans les formulaires. Une simple
sauvegarde ne peut pas approuver ou publier. Le service contrôle également les
permissions et transitions ; une requête forgée ne suffit pas à les contourner.

L’auteur est identifié à la première sauvegarde dans l’administration si aucun
auteur n’est connu. Il n’est pas attribué rétroactivement par la migration ou le
seed. La revue exige une personne différente de l’auteur, même pour un superuser.
Les sources et la complétude sont vérifiées avant soumission, approbation et
publication ; une leçon demande notamment objectifs et points essentiels.

Toute modification éditoriale d’un contenu approuvé/publié le remet en brouillon
et retire son approbation courante. Modifier, ajouter, déplacer ou supprimer une
section ou question invalide son étape parente. Le journal éditorial conserve les
transitions, leurs dates, l’acteur des décisions et les invalidations automatiques.
Ces dernières peuvent avoir un acteur vide ; les changements administratifs ont
également le journal natif Django. Les dates d’ajout/import des anciennes lignes
correspondent à l’entrée dans ce suivi, pas à une date historique de rédaction inventée.

Une **approbation interne n’est jamais présentée comme un agrément officiel**.
Le code ne remplace pas la revue médicale humaine ni ne certifie les qualifications
des personnes auxquelles l’administrateur donne des permissions.

Trois groupes ont été préparés, sans créer de comptes :

| Groupe | Droits principaux |
| --- | --- |
| Secours RDC — Rédaction | Consulter, créer, modifier ; gérer sections/questions ; soumettre en revue et retirer en brouillon. |
| Secours RDC — Revue | Consulter, modifier, soumettre et approuver en interne ; aucune permission de publication ajoutée. |
| Secours RDC — Publication | Consulter, modifier et publier les contenus déjà approuvés ; aucune permission d’approbation ajoutée. |

Les permissions de consultation/modification sont communes aux trois groupes ;
un changement effectué par n’importe lequel d’eux exige une nouvelle revue.
La suppression des formations et étapes n’est pas accordée par ces groupes.
L’affectation de comptes staff réels reste une décision de l’administrateur.
`init_content_roles` est relançable : il ajoute les permissions prévues aux groupes
et ne supprime pas les éventuelles permissions attribuées manuellement.

### Confidentialité des médias

Les nouveaux fichiers pédagogiques sont stockés dans `private_content/`, hors du
répertoire public `media/`. Les illustrations et vidéos sont servies par des vues
qui contrôlent publication ou permission d’aperçu, avec `Cache-Control: private,
no-store`. Les liens des champs de fichiers de l’admin passent par ces mêmes vues.
Les médias utilisateurs du prototype n’ont pas été déplacés ni supprimés.

## Données et démonstration

Les migrations `0001` et `0002` sont conservées sans modification. Les ajouts sont :

- `0003` : métadonnées éditoriales et pédagogiques, permissions, sections et journal.
- `0004` : classement dans les nouvelles colonnes — niveau 1 en prévention,
  niveaux 2 à 4 en premiers secours. Les textes et statuts existants restent intacts.
- `0005` : libellés d’administration et dates d’ajout/import du suivi éditorial.

Les niveaux existants ont un nouveau statut de formation initialisé à brouillon ;
aucune approbation n’a été déduite du texte du prototype. Les 12 leçons à rédiger,
les questions existantes et les évaluations incomplètes sont conservées. Les
personnes ayant rédigé ces contenus n’étant pas établies, aucun nom n’a été inventé.

`seed_demo` a préparé **Prendre en main Secours RDC** : une leçon non clinique
avec trois sections, objectifs et points essentiels, puis trois questions avec
explications. Cette démonstration est en brouillon, sans auteur ou approbateur
inventé, et accessible à l’équipe depuis l’administration. La commande est
idempotente et ne réécrit pas une démonstration existante.

Sa publication réelle doit suivre le même circuit humain que les autres contenus.
La route publique `/formation/demonstration/` indique donc actuellement une
préparation tant que l’équipe ne l’a pas publiée. Le parcours complet est vérifié
sur copie temporaire, avec des auteurs/relecteurs de test et une illustration non
clinique créée uniquement pour les essais. Aucun de ces comptes ou médias de test
n’est ajouté à la base ou aux médias réels.

## Vérifications réellement exécutées

- Référence initiale : les **19 tests de phase 1** passaient avant modification.
- Sauvegardes SQLite horodatées avant migrations et changements de données dans
  `backups/`, dont `db_20261119_130959_009887.sqlite3` (référence avant phase 2).
- Application de `0003` à `0005` à une copie de cette référence : **21 tables
  historiques comparées**, chaque ancienne ligne et ancienne colonne conservée.
  Les nouvelles permissions/content types sont autorisés à s’ajouter ; les tables
  internes SQLite et le journal des migrations évoluent normalement.
- Application des migrations à la base locale après sauvegarde.
- `manage.py check` : aucune erreur ; `makemigrations --check --dry-run` : aucun
  changement manquant ; `migrate --check` : aucune migration en attente.
- **37 tests réussis** : acquis phase 1, transitions et permissions, refus de
  l’auto-approbation, actions forgées, invisibilité des brouillons/revues/approbations,
  aperçus protégés et sans achèvement, invalidation des sections/questions,
  validation des sources/options/alternatives, contenus vides, médias privés,
  suppression de média avec repli, vidéo manquante et transcription, HTML échappé,
  ordre des sections, retrait sans perte d’achèvements, reprise et quiz, sessions
  isolées, groupes et démonstration idempotents.
- Chrome Windows local avec Playwright, profil et base temporaires : **18 vues**
  à **360, 768 et 1440 px** (catalogue, démonstration, programme, leçon, quiz,
  correction). Pas de débordement, destination active correcte, footer atteignable.
  Parcours leçon → quiz échoué → reprise → quiz réussi à 100 % ; persistance après
  rechargement, nouvelle session à zéro, image avec alternative, média interrompu
  masqué, absence de bloc vidéo vide, accès anonyme à l’aperçu refusé puis accès
  avec le compte de test autorisé. **Aucune erreur JavaScript**.
- Captures et rapport dans `docs/verification-phase-2/` ; inspection visuelle de
  vues représentatives mobile, tablette et ordinateur. Les captures de page entière
  figent la barre mobile à la hauteur initiale de la fenêtre ; son dégagement final
  a été contrôlé après défilement en bas.

Commandes de reproduction :

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe tools/verify_migration.py
.\.venv\Scripts\python.exe tools/check_phase2.py
```

Le dernier script exige Chrome Windows à l’emplacement standard et les dépendances
de `requirements-dev.txt`. Il publie uniquement dans une copie temporaire et ferme
le serveur de test (port 8766) ainsi que le navigateur en fin de vérification.

## Contenus restants et limites

Les contenus cliniques, illustrations et vidéos pédagogiques restent à rédiger,
produire et relire par des personnes compétentes. Les évaluations initiales restent
à compléter et réviser. La démonstration non clinique attend elle aussi une vraie
attribution d’auteur et revue avant publication sur cette base locale.

Il n’y a pas de gestion parallèle de versions : modifier un contenu publié le
retire immédiatement du public jusqu’à nouvelle revue/publication. Les achèvements
historiques sont conservés ; ils ne sont pas invalidés automatiquement après une
révision pédagogique. Un versionnement des leçons et des acquis reste un chantier
distinct. Le journal est celui des décisions, pas un historique complet des textes.

Le stockage privé utilise le serveur Django ; il n’apporte ni transcodage vidéo ni
hébergement externe. Conserver `private_content/` avec la base lors d’une sauvegarde
complète : `backup_db` sauvegarde uniquement SQLite. Les permissions reposent sur
les affectations Django ; les écritures ORM directes de scripts de confiance restent
sous la responsabilité de l’administrateur et ne doivent pas contourner le service
éditorial par `QuerySet.update()`.

Aucun téléphone physique, lecteur d’écran, caméra/microphone réel, IA Ollama réelle
ou mode hors connexion n’a été testé dans cette phase. SOS, jeux et salubrité restent
dans le périmètre fonctionnel acquis en phase 1, sans génération de nouveau protocole.

Lancement local : `.\.venv\Scripts\python.exe manage.py runserver`, puis
http://127.0.0.1:8000/. Pour l’équipe : suivre le mode d’emploi du README.
