# Phase 1 réalisée — 19 novembre 2026

## État livré

Monolithe Django, SQLite et modèles conservés dans `core`, avec les mêmes tables
et la migration `0001_initial.py` intacte. Aucun dépôt `.git` n'était présent dans
cette copie : un instantané des sources et une sauvegarde SQLite ont été créés
dans `backups/` avant modification. Aucun déploiement.

Environnement local créé avec Python 3.14.6, Django 5.2.19 LTS, Pillow et requests.
Les [notes officielles Django 5.2](https://docs.djangoproject.com/en/5.2/releases/5.2/)
confirment le support de Python 3.14 depuis 5.2.8. L'ancienne version 5.1.15 décrite
dans l'état initial n'était pas installée ici : la référence HTTP avant modification
du code a été mesurée sous 5.2.19, avec six pages en 200 et `check` sans erreur.

## Architecture et présentation

- `core/views.py` : pages générales ; `core/formation_views.py` : Formation ;
  `core/api_views.py` : API du prototype.
- `core/services/formation.py` : disponibilité, identité de session, ordre des
  prérequis, achèvements et correction ; services séparés pour guides et géographie.
- `core/forms.py` : validation salubrité ; `core/validation.py` : coordonnées.
- `templates/base.html`, `templates/includes/` : en-tête, navigation et footer.
- `static/css/site.css`, styles et scripts par espace : ressources locales,
  bleu profond, SOS rouge, focus visible, lien d'évitement, réduction des animations.
- Quatre destinations principales, navigation basse sous 768 px, destination
  active, marge basse incluant la zone de sécurité mobile, footer partagé.
- Routes historiques conservées ; nouvelles routes de niveau et d'étape sous
  `/formation/niveau/<id>/` et `/formation/etape/<id>/`.

Accueil et Formation utilisent les compteurs réels. Aucun partenaire, actualité,
certificat ou taux de progression fictif. La page installation décrit les limites
actuelles ; aucun service worker n'est enregistré comme un faux mode hors connexion.

## Formation et règles

Catalogue et étapes ordonnés par leurs numéros en base, sans hypothèse sur le
nombre de niveaux. L'ensemble des étapes prévues constitue le dénominateur ;
seuls les achèvements d'étapes actuellement publiées et complètes sont acquis.
Un contenu retiré de publication n'est plus compté comme acquis.

Les étapes et niveaux se débloquent dans l'ordre global. Une étape en préparation
ou un niveau vide bloque la suite. Le détail d'un niveau reste consultable pour
comprendre les prérequis. Les accès directs GET et POST aux étapes sont contrôlés.
Leçon : achèvement explicite par POST CSRF. Quiz : correction serveur, options et
explications en base, seuil par niveau (80 % par défaut, modifiable dans l'admin).
Une réponse absente ou invalide est incorrecte. Une réussite et le meilleur score
restent conservés après une nouvelle tentative échouée. Aucun certificat émis.

`ProgressionUtilisateur.session_id` isole les visiteurs. Le lien utilisateur est
renseigné si un compte Django est déjà authentifié ; inscription et fusion de
sessions ne sont pas implémentées. Les cookies donnent accès à la progression :
leur suppression ou expiration empêche de la retrouver. La clé locale de
développement est stable dans `.local-secret` et exclue du versionnement.

La migration `0002` ajoute `EtapeNiveau.statut` (brouillon, revue humaine, publié)
et `NiveauFormation.seuil_reussite`, et change seulement le défaut des nouvelles
participations salubrité. Les anciennes participations gardent leur statut.
Les textes existants sont conservés ; toutes les étapes existantes démarrent en
brouillon. Les 12 leçons à rédiger et les évaluations incomplètes restent en
préparation. Les publications doivent suivre une revue humaine dans l'administration.
Le statut publié est une décision éditoriale, pas une preuve d'agrément.

## Corrections ciblées SOS et défis

Recherche de guides normalisée par accents et casse. Texte vide, absence de guide
actif exploitable ou image seule : aucun appel au modèle de texte ou de vision.
Audio non transcrit : erreur explicite, aucune génération silencieuse. Une image
avec un texte permettant de choisir un guide peut utiliser la vision ; le repli
reste possible sans Ollama. Les réponses rappellent le statut de prototype.
L'annuaire est indicatif et non vérifié localement. L'historique conversationnel
n'est pas transmis au modèle dans ce lot.

Salubrité : CSRF, validation des images et champs par formulaire Django, nouvelles
participations en attente de revue. Le jeu conserve ses six questions, les
explications, le chronomètre, le partage, la sauvegarde et la reprise. L'API vérifie
0 à 6 bonnes réponses et un score entre `20 × bonnes` et `20 × bonnes + 60`.
Ce contrôle ne constitue pas une protection anti-triche complète.

## Vérifications exécutées

- `manage.py check` : aucune erreur.
- `manage.py makemigrations --check --dry-run` : aucun changement manquant.
- `manage.py test` : **19 tests réussis**, base de test, fixtures non cliniques.
  Progression réelle, sessions isolées, compte optionnel, GET sans achèvement,
  POST idempotent, CSRF, verrouillage étapes et niveaux, contenus vides/brouillons,
  quiz incomplet, score forgé, reprise et seuil configurable, accents et casse,
  demandes sans guide/audio vide/image seule sans IA, repli simulé, salubrité et scores.
- `tools/verify_migration.py` sur la sauvegarde avant migration : application de
  `0002` sur copie et comparaison exacte de toutes les anciennes colonnes de
  **21 tables**, sans afficher les enregistrements. Les tables internes SQLite
  et l'historique des migrations sont exclus de cette comparaison car ils évoluent
  normalement. Puis sauvegarde supplémentaire et migration de la base locale.
- Chrome local sans interface, via Playwright, sur une copie temporaire de SQLite :
  quatre espaces × 360, 768, 1440 px, navigation active, pas de débordement horizontal,
  footer atteignable sans recouvrement final ; lien d'évitement testé au clavier.
  Cycle du jeu : réponse et explication, changement de question, fin au chronomètre,
  enregistrement puis reprise. Aucune erreur JavaScript. Préférence de réduction
  des animations reconnue.
- Captures dans `docs/verification/` et rapport `responsive.json`. Inspection visuelle
  des vues représentatives desktop, tablette et mobile effectuée. Les captures de
  page entière figent la navigation fixe à la hauteur de la fenêtre initiale ; le
  contrôle du footer a été fait après défilement en bas de page.

Le connecteur Browser intégré ne démarrait pas (`CreateProcessWithLogonW failed`),
d'où l'utilisation du Chrome local avec un profil temporaire de test. Aucun profil
personnel utilisé. Les essais ont été exécutés sur cet environnement Windows ;
aucun appareil mobile physique, microphone, caméra, IA Ollama réelle ou mode hors
connexion n'a été validé. Les fichiers image/vidéo du jeu manquants gardent leur repli.

## Reprise

Prochaine étape éditoriale : rédiger les leçons, compléter les évaluations,
faire relire les contenus par des professionnels, puis publier étape par étape.
Ne pas marquer les textes d'attente comme publiés pour débloquer artificiellement
le parcours. Les comptes complets, la reprise multi-appareils, l'annuaire vérifié,
le mode hors connexion robuste et le déploiement restent hors de cette phase.

Commandes et configuration : voir le README à la racine.
