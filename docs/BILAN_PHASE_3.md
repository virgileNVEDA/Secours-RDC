# Phase 3 — Jeux et défis V1

Livraison locale du 19 novembre 2026. Django, templates serveur, CSS/JavaScript
simple et SQLite conservés. Aucun déploiement ni service acheté.

## Référence et conservation

Lecture des instructions, bilans précédents et README ; examen du jeu, de son
JavaScript, de l’API des scores et du circuit éditorial. Les **37 tests** existants
passaient avant modification. La copie ne contient toujours pas de dossier Git.

Le défi initial démarrait à l’ouverture, embarquait six questions médicales et
leurs solutions dans JavaScript, changeait de question après 4,5 secondes et
déclarait au serveur un score calculé dans le navigateur. Les bornes de phase 1
ne garantissaient pas la correction de ce score.

Sauvegarde de référence : `backups/db_20261119_134356_908724.sqlite3`. Une nouvelle
sauvegarde a été créée avant application locale des migrations. Les sources du
jeu historique sont aussi conservées dans `backups/jeu_sources_*.zip`.

Les migrations `0001` à `0005`, modèles, identifiants, données de Formation, médias
utilisateurs et anciens scores sont conservés. Les nouveaux modèles restent dans
`core` : aucun nouveau framework ou application Django vide.

## Page Jeux et défis

La route historique `/jeu/` devient le catalogue de trois parcours :

- **60 secondes pour sauver une vie** : accès aux règles puis démarrage explicite.
- **Quiz thématiques** : entraînement sans chronomètre, classé par évaluation associée.
- **Mises en situation** : scénarios publiés avec plusieurs décisions.

Seuls les parcours alimentés par des contenus réellement disponibles proposent un
accès. Les autres affichent « En préparation », sans faux bouton. L’accès au défi
salubrité est conservé. L’historique montre les huit parties les plus récentes de
la session ; les aperçus privés en sont exclus. Le lien de partage concerne le
catalogue, sans divulguer une URL de résultat personnel.

La navigation active est correcte pour catalogue, règles, partie, résultats et
aperçu de scénario. Le squelette, footer et navigation mobile des phases précédentes
sont réutilisés. Aucun fichier image/vidéo absent n’est sollicité par ces parcours.

## Questions partagées et publication

La banque éditoriale reste **QuestionQuiz**. Une question n’est pas copiée dans un
modèle séparé pour les jeux : Formation et Jeux utilisent les mêmes identifiants,
choix, solution et explication. L’instantané d’une partie conserve ce qui a été
proposé ; ce n’est pas une nouvelle banque à rédiger.

Deux champs ont été ajoutés : `autorise_jeux`, faux par défaut, et `provenance`.
La sélection publique exige simultanément :

- une question explicitement autorisée pour les jeux ;
- une étape de type quiz publiée et complète ;
- une formation publiée, distincte de la démonstration Formation ;
- des choix, une solution et des explications valides.

Changer une question, son autorisation ou sa provenance invalide son étape comme
en phase 2. Il faut suivre à nouveau revue, approbation et publication. Une formation
ou évaluation retirée/en revue n’alimente plus les nouvelles parties.

Les six questions médicales du JavaScript historique ont été importées par la
migration `0007` dans **QuestionQuiz**, sans réécrire les questions déjà en base.
Elles sont **non affectées à une étape**, désactivées pour les jeux, avec leur
provenance explicite. L’équipe doit les rattacher à une évaluation appropriée,
harmoniser les éventuelles formulations proches, vérifier leurs contenus et
sources, puis suivre le circuit éditorial. Aucun protocole ni approbation
professionnelle n’a été inventé pour les rendre disponibles.

Le JavaScript public ne contient plus ces questions, leurs réponses ou les règles
de score. L’administration conserve la saisie des options une par ligne et de la
bonne réponse numérotée à partir de 1, sans changer les indices historiques en base.

## Partie, correction et score côté serveur

`core/services/jeux.py` porte la sélection, l’horloge et les transitions ;
`core/jeu_views.py` contrôle session, permissions, formulaires POST et présentation.
Les templates sont dans `templates/jeux/`, les styles dans `static/css/jeux.css`.
`static/js/jeu.js` n’assure que l’affichage du temps et le partage facultatif.

Une partie a un UUID, une session propriétaire, un mode et un instantané privé
des questions ou du scénario. Le navigateur ne reçoit que la question courante
et ses choix, puis la correction après réponse. Il ne choisit pas sa question
suivante ni ne transmet un score reconnu par le serveur.

Toutes les écritures passent par POST avec CSRF. Un jeton de lancement réutilisé
dans la même session retrouve la même partie, sans réinitialiser le temps. Une
réponse est unique par `(partie, numéro)` : une double soumission ne la remplace
pas. Les changements d’état sont atomiques ; une écriture neutre prend le verrou
SQLite avant lecture, car `SELECT FOR UPDATE` seul ne suffit pas sur SQLite.
Les répétitions de fin ou de continuation ne recréent pas de résultat ni d’échéance.

L’ancienne route `/api/score-jeu/` est conservée avec une réponse **410** explicite
et n’enregistre plus les scores déclarés par le navigateur. `ScoreJeu` reste une
archive inchangée du prototype. Ses anciennes lignes n’ayant pas d’identité de
session fiable, elles ne sont pas attribuées arbitrairement aux visiteurs actuels.
Les nouveaux résultats sont stockés dans `PartieJeu` et ses `ReponseJeu`.

### Défi chronométré

1. GET affiche les règles ; seul POST « Démarrer » ouvre une partie.
2. Le serveur choisit sans doublon jusqu’à six questions disponibles et ouvre une
   échéance de **60 secondes de temps de réponse cumulé**.
3. Une réponse acceptée consomme le temps écoulé et suspend l’horloge. Sa correction
   reste visible sans limite de lecture et sans changement automatique de question.
4. POST « Continuer » ouvre la question suivante avec le temps restant. Recharger
   ou envoyer deux fois ce POST ne remet pas le temps à zéro.
5. À l’échéance exacte ou après, aucune nouvelle réponse n’est créditée. Le JavaScript
   demande la clôture à zéro, mais le serveur vérifie lui-même l’heure. Une requête
   d’expiration anticipée ne peut pas provoquer une fin arbitraire.
6. La partie finit après la dernière correction, à l’expiration ou sur arrêt explicite.

Le pourcentage est `100 × bonnes réponses // nombre de questions proposées`.
Les questions sans réponse restent dans le dénominateur et sont comptées séparément.
Il n’y a plus de bonus de vitesse déclaré par le navigateur. Les quiz thématiques
n’ont aucune échéance et utilisent la même correction avec lecture libre.

Si l’onglet est fermé, aucun travail de fond ne modifie la base à l’échéance : le
délai reste opposable au prochain POST. GET ne démarre ni ne termine une partie.
Sans JavaScript, le compteur ne s’anime pas ; la vérification serveur reste active,
et un bouton permet de vérifier le temps restant. La partie n’est pas utilisable
hors connexion.

### Contenu modifié pendant une partie

La version des sources est vérifiée de nouveau avant l’affichage et chaque action.
Si un contenu est retiré ou modifié, la suite est interrompue ; la clôture enregistre
un état annulé. Les anciennes réponses sont conservées, mais les questions et
corrections retirées ne sont plus exposées, même dans un ancien résultat.

## Moteur de scénarios

`ScenarioJeu` réutilise `ContenuEditorial`, ses sources, auteur, approbateur,
dates, journal, permissions et transitions. Ses étapes `NoeudScenario` contiennent
contexte et éventuellement bilan. Chaque `ChoixScenario` définit proposition,
conséquence pédagogique, explication, cohérence et étape suivante.

Le premier ordre est le départ. Chaque décision propose au moins deux choix et
au moins un choix cohérent ; les fins contiennent un bilan. Avant revue/publication
ou démarrage, le graphe est vérifié : 2 à 100 étapes, toutes accessibles, aucune
boucle, transitions dans le même scénario, chemin fini. La branche suivie vient
du choix enregistré côté serveur ; un identifiant d’étape forgé est ignoré.

Le résultat rapporte les décisions cohérentes et celles à revoir sur le chemin
réellement parcouru. Un arrêt avant la fin est indiqué explicitement ; son
pourcentage ne représente pas un scénario achevé. Aucune décision de jeu ne
termine une Formation ni ne délivre de certificat.

L’administration gère scénario, étapes, choix, recherches, ordres et liens d’aperçu.
Les groupes Rédaction, Revue et Publication ont été étendus aux scénarios avec les
mêmes permissions séparées et le refus d’auto-approbation de l’auteur. Modifier
une étape ou un choix invalide l’approbation du scénario. Aucun compte d’équipe
ou mot de passe n’a été créé automatiquement.

## Démonstration non clinique privée

`seed_scenario_demo` a créé **Retrouver son parcours sur Secours RDC** : deux
décisions, quatre choix, deux fins possibles et des explications sur la navigation
et les étapes en préparation. La commande est idempotente et ne réécrit pas la
démonstration. Elle reste en brouillon, sans auteur ou approbateur inventé.

Un compte actif **staff**, avec `core.view_scenariojeu`, peut ouvrir l’aperçu depuis
l’admin ou la rubrique privée du catalogue. Le démarrage est un POST protégé ;
les résultats portent le marqueur aperçu, restent liés à cette session et sont
exclus de l’historique public. L’accès est vérifié sur chaque requête. Le marqueur
`demonstration=True` exclut ce scénario des jeux publics, même s’il est publié.

Un scénario public doit être publié, hors démonstration ; sa formation associée,
si renseignée, doit aussi être publiée. Aucun scénario clinique n’a été généré.

## Vérifications exécutées

- Migrations `0006` et `0007` appliquées à une copie de la référence de phase 2 :
  **23 tables historiques comparées**, toutes les anciennes lignes et colonnes
  conservées. Les nouveaux champs, tables, questions, permissions et content types
  sont des ajouts. Puis sauvegarde et application sur la base locale.
- **58 tests réussis**, dont les tests conservés des phases 1 et 2. Le test de
  l’ancienne API des scores attend désormais son retrait explicite en 410.
- Jeux : publication et autorisation, formation privée/démonstration/quiz incomplet
  exclus, démarrage POST/CSRF et jeton idempotent, correction serveur, faux score,
  choix inventé/hors ordre, doublons, contrainte unique, isolation des sessions,
  expiration exacte, pause de deux heures en correction simulée, continuation
  répétée sans remise à zéro, expiration anticipée refusée, entraînement sans
  limite de temps, retrait des sources, six questions maximum, API historique retirée.
- Scénarios : aperçu protégé, deux branches et bilans, conséquences et explications,
  doubles réponses, transitions forgées, boucles et nœuds isolés refusés,
  transition entre scénarios refusée, permissions de publication et invalidation.
- Chrome local/Playwright : **27 vues** à **360, 768 et 1440 px**. Catalogue, règles,
  question, correction, résultat, chronomètre, expiration, scénario et bilan privé.
  Navigation active, absence de débordement et médias absents, footer atteignable,
  lien d’évitement et choix radio au clavier, correction conservée après rechargement,
  résultat réel à 66 % avec une erreur, scénario privé à 50 %, accès anonyme refusé,
  autre session sans historique et sans accès au résultat. Aucune erreur JavaScript.
- Le script vérifie aussi **deux POST de réponse simultanés** sur SQLite fichier :
  une seule réponse enregistrée. Les comptes, publications et parties d’essai sont
  créés uniquement dans une copie temporaire ; aucune publication médicale réelle.
- L’expiration navigateur est testée en plaçant l’échéance de cette copie dans le
  passé, puis en laissant le navigateur demander la clôture réelle au serveur.
  Les tests unitaires contrôlent aussi l’échéance exacte ; il ne s’agit pas d’un
  chronométrage de précision sur appareil physique.
- Contrôle des quatre espaces et nouvelle vérification du lecteur Formation sur
  copie avec les scripts des phases précédentes. Captures et rapports dans
  `docs/verification/`, `docs/verification-phase-2/` et `docs/verification-phase-3/`.
- `manage.py check`, `makemigrations --check --dry-run`, `migrate --check` et
  `pip check` : contrôles sans erreur. Le JavaScript des jeux ne contient plus de
  banque de questions médicales ni de solutions.

Commandes de reproduction :

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe tools/verify_migration.py
.\.venv\Scripts\python.exe tools/check_responsive.py
.\.venv\Scripts\python.exe tools/check_phase2.py
.\.venv\Scripts\python.exe tools/check_phase3.py
```

Les scripts navigateur utilisent Chrome Windows à son emplacement standard et
`requirements-dev.txt`. Le script de phase 3 utilise un serveur temporaire sur le
port 8767 et ferme ses ressources. Les publications des essais restent sur copie.

## Contenus nécessaires et limites

Sur la base réelle, les parcours publics restent en préparation faute de questions
publiées et explicitement autorisées. Il reste à affecter et relire les six questions
historiques importées, vérifier les autres évaluations, renseigner leurs sources,
et publier les contenus appropriés par de vraies personnes autorisées. Les scénarios
cliniques restent à rédiger et relire. L’approbation interne n’est pas un agrément
officiel et ne remplace aucune revue médicale humaine.

Les résultats sont ceux de la session, sans compte complet ni fusion entre appareils.
Les archives `ScoreJeu` restent séparées. Il n’y a pas de classement public,
de protection anti-triche complète ou de qualification délivrée. L’entraînement
permet naturellement de revoir et mémoriser les solutions.

Les instantanés assurent la cohérence d’une partie, pas un système complet de
versions éditoriales. Une modification ou un retrait annule sa continuation ; aucun
mécanisme ne remplace silencieusement ses questions par de nouvelles questions.
La base conserve l’historique des essais, sans purge automatique dans ce lot.

Pas de nouveau protocole médical, image, vidéo ou preuve de validation professionnelle
générés. Aucun appareil mobile physique, lecteur d’écran, IA réelle ou mode hors
connexion testé. Les essais responsive sont ceux de Chrome sur cet environnement
Windows, avec largeurs de fenêtre simulées.

Lancement : `.\.venv\Scripts\python.exe manage.py runserver`, puis
http://127.0.0.1:8000/jeu/. Administration : voir le README actualisé.
