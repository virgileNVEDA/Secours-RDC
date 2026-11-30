# Catalogue pédagogique Secours RDC — état d'intégration

## Catalogue prévu

La commande `python manage.py seed_academie` crée les parcours 1 à 3.
La commande `python manage.py seed_catalogue_complet` ajoute les parcours 4 à 18.

| N° | Formation | Domaine |
|---:|---|---|
| 1 | Fondamentaux de prévention et sécurité | Prévention |
| 2 | Premiers secours : reconnaître et alerter | Premiers secours |
| 3 | Intervention organisée et situations complexes | Premiers secours |
| 4 | Plaies, saignements et hémorragies | Premiers secours |
| 5 | Brûlures et accidents thermiques | Premiers secours |
| 6 | Étouffement et obstruction des voies respiratoires | Premiers secours |
| 7 | Réanimation cardio-pulmonaire et défibrillateur | Premiers secours |
| 8 | AVC, crise cardiaque et urgences neurologiques | Premiers secours |
| 9 | Fractures, traumatismes et blessures de la tête | Premiers secours |
| 10 | Premiers secours chez l'enfant et le nourrisson | Premiers secours |
| 11 | Premiers secours aux personnes âgées et vulnérables | Premiers secours |
| 12 | Urgences pendant la grossesse et après l'accouchement | Premiers secours |
| 13 | Hygiène, infections et prévention des maladies transmissibles | Prévention |
| 14 | Incendies, évacuation et sécurité domestique | Prévention |
| 15 | Accidents de circulation et sécurité routière | Prévention |
| 16 | Catastrophes, inondations et préparation communautaire | Prévention |
| 17 | Sécurité au travail, écoles et lieux publics | Prévention |
| 18 | Secours psychologiques et accompagnement après un choc | Premiers secours |

## Composition du contenu

Les parcours 4 à 18 contiennent chacun trois leçons structurées (trois sections par leçon), une évaluation de trois questions avec correction et des points clés. Une durée indicative est affichée sur chaque parcours ; elle sert à planifier l'apprentissage et ne constitue pas une durée de certification. Les trois premiers parcours préexistants sont conservés. Les contenus nouvellement ajoutés restent en brouillon.

## Supports multimédias et jeux

Le modèle de ressources pédagogiques accepte les documents, audios, vidéos et liens externes. Les leçons peuvent également porter une vidéo avec description et transcription. Le projet possède des modes de jeu quiz, défi chronométré et scénario interactif. Ces capacités techniques ne signifient pas que chaque leçon possède déjà son propre fichier audio, vidéo ou PDF : les médias doivent être fournis et associés aux leçons.

## Langues

Les langues disponibles dans les données de référence sont français, Lingala, Kiswahili, Tshiluba et Kikongo. La présence des langues dans la base ne constitue pas une traduction des 18 formations. Le catalogue ajouté est rédigé en français ; la traduction complète et l'interface de sélection par leçon restent à intégrer.

## Procédure d'intégration des données

Sur l'environnement applicatif habituel, après récupération du code :
```bash
python manage.py seed_academie
python manage.py seed_catalogue_complet
```

Ces commandes alimentent la base de données de l'environnement où elles sont exécutées. Les tests `core.test_catalogue_complet` vérifient les volumes attendus, la relance sans doublon et la protection d'un parcours déjà publié. Ils doivent être exécutés avec `python manage.py test core.test_catalogue_complet`. Aucun déploiement Railway n'est effectué par cette modification.

## Sécurité éditoriale

Les contenus de secours et de santé sont des bases pédagogiques introductives. Ils ne constituent ni une certification ni un protocole médical validé localement. Ils doivent être relus par des professionnels de santé et adaptés aux ressources et services d'urgence réellement disponibles en RDC avant toute publication publique.
