# État initial — analyse du prototype des 18 et 19 novembre 2026

Constats antérieurs aux corrections ; vérifier l'état courant avant d'agir.

## Base et fonctions

Django, templates HTML/CSS/JS, SQLite, Ollama côté serveur. L'environnement
fourni utilisait Django 5.1.15. Les six pages `/`, `/chat/`, `/formation/`,
`/jeu/`, `/installation/`, `/salubrite/` ont répondu HTTP 200 via le client de
test Django. Le contrôle système standard n'a signalé aucune erreur ; ce n'est
pas une validation de production ou médicale.

- 12 modèles dans l'administration.
- 8 catégories et 8 guides, tous en français ; 5 langues seulement déclarées.
- 4 niveaux et 16 étapes, dont 12 leçons à rédiger et 4 évaluations.
- 5 questions en base, toutes dans la première évaluation.
- 6 questions du jeu stockées séparément dans son JavaScript.
- 8 structures de santé dans les données initiales, sans preuve de vérification
  locale des coordonnées, horaires et disponibilités.
- Modèles progression/certificat présents mais inexploités par les pages.

## Problèmes constatés

1. `formation()` rend une page statique : progression 25 % en dur et boutons
   `href="#"`. Les 12 leçons contiennent un texte d'attente.
2. `_trouver_guides('brulure')` trouve un guide ; `brûlure`, `brûlé` et
   `mon enfant est brûlé` n'en trouvent pas dans les données initiales.
3. Sans guide ou avec une demande vide, `api_ask` appelle encore le modèle.
4. Les messages précédents ne sont pas transmis lors de la demande suivante.
5. Sans faster-whisper optionnel, un audio peut rester non transcrit et
   déclencher quand même un appel au modèle.
6. Le repli sur les étapes d'un guide si Ollama échoue fonctionne côté serveur ;
   il ne signifie pas IA hors connexion sur téléphone.
7. Aucune page ne référence le manifeste ni n'enregistre le service worker
   présents dans `static/`.
8. L'API du jeu a accepté 60 000 points et 999 bonnes réponses.
9. Le formulaire salubrité n'envoie pas de jeton CSRF : POST rejeté en 403.
   Les nouvelles publications ont `approuve=True` par défaut.
10. Styles embarqués et apparence différente selon les pages. La maquette bleue
    n'est pas encore implémentée.
11. Images et vidéo référencées par le jeu absentes, avec états de remplacement.
12. Configuration de développement : DEBUG, hôtes génériques et clé de
    développement. À revoir avant tout déploiement.

## Limites de la vérification

Les écritures ont été essayées sur des copies temporaires de la base.
Les appels IA ont été simulés. Aucun essai de qualité Ollama réelle, caméra,
microphone sur appareil physique, installation ou hors connexion n'a été réalisé.
Les références déclarées ne prouvent pas une validation médicale ou un agrément.
