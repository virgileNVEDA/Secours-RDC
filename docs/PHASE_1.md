# Phase 1 — socle et Formation

## Résultat attendu

Une application Django navigable, cohérente sur mobile et ordinateur, avec un
squelette commun et un moteur de Formation connecté à la base. L'IA reste une
fonctionnalité de SOS et n'est pas nécessaire au démarrage des autres pages.

## A. Architecture et environnement

- Établir le fonctionnement de référence, examiner les modifications locales.
- Utiliser un environnement Python isolé ; sauvegarder la base avant migration
  ou modification de données. Conserver les médias et les migrations existantes.
- Garder les modèles dans `core` initialement, mais séparer vues, services
  guide/recherche, géographie, IA et présentation selon leur responsabilité.
- Organiser un monolithe Django simple, sans réécriture dans un autre framework.
- Après référence initiale, passer à une branche Django maintenue compatible,
  de préférence 5.2 LTS ; documenter paramètres et procédure de démarrage.

Orientation possible : `templates/base.html`, `templates/includes/`, templates
par espace, `static/css/`, `static/js/`, `core/services/` et vues par domaine.
Adapter à l'inspection ; éviter les déplacements et wrappers sans utilité.

## B. Squelette, navbar et footer

- Quatre destinations : Accueil, Urgence SOS, Formation, Jeux et défis.
- Navbar desktop commune, navigation mobile basse, destination active.
- Footer commun et contenu accessible jusqu'en bas malgré les barres fixes.
- Identité cohérente, cartes, boutons, espacements, conteneurs et typographie.
- Référence : `docs/references/maquette-secours-rdc.jpeg`. Reprendre la direction
  bleue/rouge sans reproduire les statistiques fictives ou utiliser l'image
  entière comme une fausse interface.
- Transformer les pages existantes pour utiliser le socle ; extraire CSS/JS en
  préservant interactions du jeu, chat et CSRF.
- Accueil : présentation, accès rapides, progression réelle si disponible et
  états vides propres. Pas d'actualités ou de partenaires inventés.
- Jeux et défis : garder le quiz et donner accès à salubrité. Ne pas ajouter de
  scénarios factices. Profil/progression : accès secondaire seulement si utile.
- SOS accessible immédiatement, sans introduction obligatoire ni compte.
- Vérifier clavier, labels, focus, contraste, tailles tactiles et réduction des
  animations ; examiner notamment 360, 768 et 1440 pixels de largeur.

## C. Formation connectée

Parcours : catalogue → niveau → leçon → évaluation → correction → reprise.

- Charger `NiveauFormation`, `EtapeNiveau` et `QuestionQuiz` depuis la base.
- Prévoir détail de niveau/étape et navigation précédente/suivante adaptée.
- Les quatre niveaux de départ restent modifiables ; ne pas figer le nombre
  dans tous les calculs de progression.
- Les leçons non rédigées sont en préparation. Distinguer rédaction/validation
  du contenu et progression de l'apprenant.
- Tester le moteur avec des fixtures non cliniques ; ne pas inventer des
  protocoles médicaux pour remplir les contenus vides.
- Corriger les quiz côté serveur, avec explications et seuil de réussite
  explicite et configurable. Ce seuil n'a pas de valeur d'agrément médical.
- Utiliser `ProgressionUtilisateur` par session visiteur, en préparant la
  compatibilité avec un compte sans imposer tout un système d'inscription.
- Écritures par POST avec CSRF. Pas d'achèvement sur GET, d'étape vide validée
  ou de contournement du verrouillage par URL directe/requête forgée.
- Compteurs et barres calculés depuis l'état enregistré, jamais en dur.
- Ne pas émettre de certificat dans ce lot ; conserver son modèle sans prétendre
  délivrer une qualification officielle.

La base initiale comporte 12 leçons à rédiger et des évaluations incomplètes.
La livraison du moteur et la production/validation médicale des contenus sont
deux travaux différents ; préciser le statut du contenu dans le bilan.

## D. Corrections ciblées liées au socle

- Normaliser les accents/casse de la recherche de guides et tester les variantes.
- Demande vide ou sans guide : réponse contrôlée sans génération médicale libre.
- Audio non transcrit : message explicite ; aucune demande IA vide silencieuse.
- Corriger le jeton CSRF du formulaire salubrité ; nouvelles participations
  soumises à une revue avant publication.
- Valider les valeurs de score du jeu. Un contrôle de bornes n'est pas un
  système complet anti-triche : indiquer la limite.
- Ne pas annoncer une PWA/hors connexion opérationnelle avant implémentation et
  vérification effective. Le simple cache de pages ne remplace pas un mode offline.

## Réception

- `manage.py check` sans erreur.
- `manage.py makemigrations --check --dry-run` cohérent avec les migrations livrées.
- Migrations applicables à une copie de la base existante sans perte de données.
- Tests pertinents : deux sessions distinctes, progression, quiz serveur,
  verrouillage, contenu non rédigé, CSRF, recherche accentuée, aucun appel IA
  sans guide et envoi salubrité.
- Quatre espaces accessibles par la navigation, état actif correct, pas de
  contenu masqué/débordement ; jeu, chronomètre et explications conservés.
- Bilan : modifications, tests réellement exécutés, limites, contenus en attente
  de rédaction/validation, prochaine étape et commande locale de lancement.

## Après cette phase

Contenus illustrés relus par des professionnels, scénarios avancés, traductions,
comptes complets, annuaire vérifié, voix/images sur appareils réels, hors
connexion robuste et déploiement. Ces chantiers ne doivent pas empêcher de
livrer le socle de la phase 1.
