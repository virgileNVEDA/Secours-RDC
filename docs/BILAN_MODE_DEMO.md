# Mode démonstration local — 19 novembre 2026

Le réglage `SECOURS_DEMO_MODE` vaut faux sans configuration. Cette copie l'active
dans `.local-settings.json`, exclu du versionnement. Mettre `false` puis redémarrer
le serveur pour revenir au mode normal ; la variable d'environnement `1` ou `0`
est prioritaire. L'accès exige DEBUG, un hôte loopback/localhost et une adresse
cliente loopback, sans confiance accordée aux en-têtes de proxy. Aucun paramètre
d'URL n'active le mode. Utilisation prévue avec `runserver` directement sur ce PC.

## Fonctions livrées

- Bandeau partagé « Mode démonstration — contenus en cours de préparation » ;
  réponses du mode local non mises en cache.
- Brouillons visibles dans Formation, détail, lecteur et médias protégés.
  Quiz soumis et corrigés côté serveur ; prérequis et leçons vides toujours bloqués.
- Démonstration non clinique existante mise en avant depuis l'accueil et le
  catalogue, avec son parcours indépendant des niveaux du prototype.
- Jeux accessibles depuis leurs liens habituels : questions rédigées des quiz
  Formation (y compris celles non autorisées pour les jeux publics dans ce mode
  local uniquement), chrono, quiz sans minuterie et scénarios au graphe valide.
  Les questions historiques non rattachées à une étape restent exclues.
- Corrections, reprise, historique et résultats cohérents dans le mode local.
  Progression et parties isolées par une identité de session préfixée `demo:` ;
  résultats locaux inaccessibles après désactivation, sans effacer les données.
  Les instantanés de parties portent aussi leur contexte de démonstration.
- En mode normal, publication et autorisation explicite des questions demeurent
  obligatoires ; les aperçus privés de l'équipe gardent leurs permissions.

Aucune migration ajoutée ou modifiée. Aucun enregistrement éditorial existant,
source, auteur, approbation ou statut modifié. Aucune publication, aucun agrément
inventé. Les deux démonstrations préparées aux phases précédentes suffisent :
aucun texte clinique ajouté. Les sauvegardes précédentes sont conservées ; aucune
migration ou modification des données locales existantes n'a été nécessaire.

## Vérifications

- Suite Django : **67 tests**, incluant les 58 tests antérieurs et 9 tests du mode
  local (configuration par défaut, boucle locale/DEBUG, visibilité, POST/CSRF,
  correction serveur, prérequis, leçon vide, médias privés, progression séparée,
  scénario, doublons, isolation et désactivation).
- `manage.py check`, `makemigrations --check --dry-run` et `migrate --check`.
- `pip check` ; contrôle responsive du mode normal : 12 vues sur les quatre
  espaces, aux largeurs 360, 768 et 1440, avec navigation active et clavier.
- `tools/check_demo.py` : copie SQLite temporaire, contenus toujours en brouillon,
  Chrome local aux largeurs 360 et 1440, **16 écrans**. Parcours depuis l'accueil,
  lecture, quiz, correction, progression à 100 % du programme non clinique,
  scénario à deux décisions et bilan ; navigation clavier, destination active,
  bandeau visible, absence de débordement et d'erreur JavaScript.
- Retour au mode normal dans un second serveur : brouillons inaccessibles,
  paramètre d'URL sans effet. Comparaison intégrale des tables pédagogiques
  avant/après le parcours navigateur : contenus inchangés.
- Captures et rapport : `docs/verification-demo/`. Les outils navigateur des phases
  précédentes forcent désormais le mode normal pour préserver leur périmètre.

Les essais utilisent exclusivement une base de test ou une copie SQLite.
Chrome automatisé ne constitue pas un essai sur téléphone physique. Les contenus
du prototype restent à rédiger/relire humainement ; les leçons vides ne peuvent
pas servir à tester un apprentissage terminé. Aucune IA réelle ni connexion hors
ligne n'a été testée pour cette livraison.

## Lancement

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Ouvrir http://127.0.0.1:8000/. Conserver les cookies et la clé `.local-secret`
pour reprendre les essais entre redémarrages.
