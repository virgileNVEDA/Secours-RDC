"""Ajoute les 15 parcours complémentaires (n° 4 à 18) au catalogue Secours RDC.

Idempotent : ne modifie jamais un contenu déjà soumis en revue, approuvé ou publié.
Les contenus sont des bases pédagogiques à faire valider par des professionnels
de santé et de sécurité avant publication. Exécuter : python manage.py seed_catalogue_complet
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from core.services.lesson_builder import construire_contenu_pedagogique\nfrom core.models import NiveauFormation, EtapeNiveau, SectionLecon, QuestionQuiz

# Chaque parcours comporte trois leçons structurées et une évaluation.
# Les domaines restent compatibles avec les choix du modèle existant.
CATALOGUE = [
{
"n":4,"titre":"Plaies, saignements et hémorragies","domaine":"secours","diff":"intermediaire","duree":55,
"desc":"Reconnaître une plaie, limiter l'exposition au sang et organiser une aide adaptée.",
"lessons":[
("Comprendre les plaies","Distinguer les blessures superficielles des situations graves.",
[("Observer sans manipuler","Repérez l'emplacement, l'étendue apparente et les circonstances. Ne fouillez pas une plaie et ne retirez pas un objet fiché."),
("Hygiène et protection","Évitez le contact direct avec le sang. Utilisez des gants ou une barrière propre si disponibles et lavez-vous les mains."),
("Signes de gravité","Un saignement abondant, une plaie profonde, une amputation ou un malaise impose une aide urgente.")],
["Observez sans explorer la plaie.","Protégez-vous contre le sang.","Alertez devant tout signe de gravité."]),
("Conduite devant un saignement","Comprendre les principes de protection et d'alerte.",
[("Alerter","Demandez rapidement une aide médicale si le saignement est important ou si la personne présente un malaise."),
("Compression","Suivez les instructions d'un opérateur de secours ou d'un formateur qualifié pour appliquer une pression directe avec une protection propre."),
("Objet fiché","Ne retirez pas un objet planté. Évitez d'appuyer dessus et attendez les secours.")],
["La sécurité de l'intervenant est prioritaire.","Ne retirez pas un objet fiché.","Suivez les consignes professionnelles."]),
("Surveillance et transmission","Transmettre les informations utiles aux professionnels.",
[("Surveiller","Restez auprès de la personne si la scène est sûre et observez tout changement."),
("Préparer l'arrivée","Dégagez un accès sûr et envoyez quelqu'un guider les secours."),
("Transmettre","Indiquez l'heure, les circonstances, les signes observés et les gestes réalisés.")],
["Ne laissez pas seule une personne en détresse.","Décrivez les faits observés.","Respectez la confidentialité."])],
"quiz":[
("Que faire devant un objet planté dans une plaie ?",["Le retirer immédiatement","Le laisser en place et alerter","Le pousser davantage"],1,"Un objet fiché ne doit pas être retiré par un intervenant non qualifié."),
("Pourquoi porter une barrière de protection ?",["Pour éviter le contact avec le sang","Pour gagner du temps","Pour cacher la blessure"],0,"La protection réduit l'exposition aux liquides biologiques."),
("Que transmettre aux secours ?",["Des suppositions","Les faits observés et les circonstances","Des informations non vérifiées"],1,"Une transmission factuelle aide les professionnels.") ]},
{
"n":5,"titre":"Brûlures et accidents thermiques","domaine":"secours","diff":"intermediaire","duree":50,
"desc":"Identifier les risques liés à la chaleur, aux liquides chauds et aux produits corrosifs.",
"lessons":[
("Reconnaître une brûlure","Identifier les circonstances et les signes qui nécessitent une prise en charge.",
[("Sources thermiques","La chaleur, les flammes, la vapeur et les liquides chauds peuvent léser la peau."),
("Produits chimiques","Un produit corrosif peut continuer à endommager les tissus. Évitez tout contact avec le produit."),
("Électricité","Une brûlure électrique peut cacher des lésions internes. Toute électrisation nécessite un avis médical urgent.")],
["Éloignez-vous de la source dangereuse.","Ne touchez pas un produit inconnu.","Les brûlures électriques nécessitent une évaluation médicale."]),
("Premiers réflexes prudents","Connaître les mesures générales sans improviser de traitement.",
[("Supprimer le danger","N'approchez que si la scène est sûre et éloignez les autres personnes du danger."),
("Refroidissement","Pour une brûlure thermique, suivez les recommandations locales de premiers secours et les instructions d'un professionnel. Évitez glace, beurre, huile et remèdes domestiques."),
("Protection","Ne percez pas les cloques et ne décollez pas un vêtement collé à la peau.")],
["Pas de glace ni de corps gras.","Ne percez pas les cloques.","Ne retirez pas un vêtement collé."]),
("Quand demander une aide urgente","Reconnaître les situations qui dépassent les gestes de base.",
[("Zones sensibles","Visage, mains, pieds, organes génitaux et articulations nécessitent une attention médicale."),
("Étendue et profondeur","Une brûlure étendue, profonde ou associée à une inhalation de fumée est une urgence."),
("Enfants et personnes fragiles","Un enfant, une personne âgée ou une personne fragile doit être évalué rapidement.")],
["En cas de doute, demandez une évaluation médicale.","Surveillez la respiration.","Transmettez la cause et l'heure de l'accident."])],
"quiz":[
("Que ne faut-il pas appliquer sur une brûlure ?",["Du beurre ou de l'huile","Une protection adaptée selon les consignes","Une aide professionnelle"],0,"Les corps gras et remèdes domestiques peuvent aggraver la situation."),
("Un vêtement collé à la peau doit être :",["Arraché","Découpé avec la peau","Laissé en place en attendant une aide adaptée"],2,"Ne décollez pas un vêtement adhérant à la brûlure."),
("Une brûlure électrique doit être :",["Ignorée si elle semble petite","Évaluée médicalement en urgence","Frottée"],1,"Les lésions électriques peuvent être plus profondes que leur apparence.") ]},
{
"n":6,"titre":"Étouffement et obstruction des voies respiratoires","domaine":"secours","diff":"avance","duree":45,
"desc":"Reconnaître une obstruction respiratoire et connaître les limites d'une intervention non professionnelle.",
"lessons":[
("Reconnaître l'étouffement","Différencier une toux efficace d'une obstruction grave.",
[("Toux et parole","Une personne qui parle et tousse efficacement peut encore faire circuler de l'air."),
("Obstruction grave","L'impossibilité de parler, de respirer ou de tousser efficacement est un signe d'urgence."),
("Appel à l'aide","Faites appeler les secours sans délai et suivez les instructions du régulateur.")],
["Évaluez la capacité à parler et tousser.","Une obstruction grave est une urgence.","Suivez les instructions des secours."]),
("Conduite encadrée","Comprendre pourquoi les gestes doivent être adaptés à l'âge et à la situation.",
[("Adulte conscient","Les gestes de désobstruction doivent être appris en présentiel auprès d'un organisme compétent."),
("Nourrisson","Les techniques diffèrent chez le nourrisson. N'appliquez jamais automatiquement les gestes destinés à l'adulte."),
("Perte de connaissance","Si la personne perd connaissance, alertez et suivez les consignes de réanimation données par les secours.")],
["Les gestes varient selon l'âge.","Ne pratiquez pas de geste non appris.","Alertez immédiatement."]),
("Prévention de l'étouffement","Réduire les risques au domicile et en collectivité.",
[("Repas","Adaptez la taille des aliments et surveillez les jeunes enfants pendant les repas."),
("Petits objets","Gardez piles, pièces et petits objets hors de portée des enfants."),
("Formation","Faites-vous former aux gestes adaptés à chaque tranche d'âge.")],
["Surveillez les repas des jeunes enfants.","Rangez les petits objets.","Actualisez votre formation."])],
"quiz":[
("Quel signe évoque une obstruction grave ?",["La personne parle normalement","La personne ne peut plus parler ni respirer","La personne tousse efficacement"],1,"L'impossibilité de parler ou respirer est un signe d'urgence."),
("Les gestes chez le nourrisson sont-ils identiques à ceux de l'adulte ?",["Oui","Non, ils sont spécifiques","Il n'existe aucun geste"],1,"Les techniques dépendent de l'âge et doivent être apprises auprès d'un formateur."),
("Que faire en cas de perte de connaissance ?",["Attendre seul","Alerter et suivre les instructions de secours","Donner à boire"],1,"La perte de connaissance impose une alerte urgente.") ]},
{
"n":7,"titre":"Réanimation cardio-pulmonaire et défibrillateur","domaine":"secours","diff":"avance","duree":60,
"desc":"Comprendre l'arrêt cardiaque, l'alerte rapide et l'apprentissage encadré de la RCP et du défibrillateur.",
"lessons":[
("Reconnaître un arrêt cardiaque possible","Identifier l'inconscience et l'absence de respiration normale.",
[("Évaluation prudente","Vérifiez la sécurité, recherchez une réponse et observez la respiration selon votre formation."),
("Respiration anormale","Une respiration absente ou anormale chez une personne inconsciente est une urgence vitale."),
("Alerte","Appelez les secours, demandez un défibrillateur disponible et suivez les instructions du régulateur.")],
["Agissez vite sans vous exposer.","Alertez immédiatement.","Suivez le régulateur."]),
("RCP : apprentissage pratique","Comprendre pourquoi la réanimation nécessite un entraînement pratique.",
[("Objectif","La RCP vise à maintenir une circulation minimale en attendant une prise en charge spécialisée."),
("Formation","La position des mains, le rythme et la profondeur doivent être appris sur mannequin avec un formateur."),
("Assistance guidée","En situation réelle, suivez les instructions téléphoniques des secours.")],
["La pratique sur mannequin est essentielle.","Ne vous fiez pas uniquement à un texte.","Demandez une formation certifiée."]),
("Défibrillateur automatisé externe","Comprendre l'utilisation guidée d'un DAE.",
[("Appareil","Le DAE analyse le rythme cardiaque et indique si un choc est conseillé."),
("Consignes vocales","Allumez l'appareil et suivez exactement ses instructions."),
("Sécurité","Personne ne doit toucher la victime pendant l'analyse ou la délivrance du choc.")],
["Le DAE guide l'utilisateur.","Suivez les messages vocaux.","Respectez les consignes de sécurité."])],
"quiz":[
("Que faire devant une personne inconsciente qui ne respire pas normalement ?",["Attendre","Alerter immédiatement et suivre les consignes de réanimation","Lui donner à boire"],1,"Il s'agit d'une urgence vitale."),
("Comment apprendre correctement la RCP ?",["Uniquement par lecture","Avec une formation pratique sur mannequin","En improvisant"],1,"La technique nécessite un apprentissage et un entraînement pratiques."),
("Pendant l'analyse du DAE, il faut :",["Toucher la victime","Écarter tout contact avec la victime","Retirer les électrodes"],1,"Personne ne doit toucher la victime pendant l'analyse.") ]},
{
"n":8,"titre":"AVC, crise cardiaque et urgences neurologiques","domaine":"secours","diff":"avance","duree":50,
"desc":"Reconnaître des signes d'alerte cardiovasculaires et neurologiques et accélérer l'accès aux soins.",
"lessons":[
("Reconnaître un AVC","Identifier des signes soudains qui nécessitent une alerte immédiate.",
[("Visage","Une asymétrie soudaine du visage peut être un signe d'AVC."),
("Bras et parole","Une faiblesse d'un bras ou un trouble soudain de la parole sont des signes préoccupants."),
("Temps","Notez l'heure de début ou la dernière heure où la personne allait bien et alertez immédiatement.")],
["Chaque minute compte.","Notez l'heure des premiers signes.","Ne conduisez pas vous-même si une aide urgente est disponible."]),
("Douleur thoracique et infarctus possible","Reconnaître les symptômes qui nécessitent une aide urgente.",
[("Signes","Une douleur ou oppression thoracique, un essoufflement, des sueurs ou des nausées peuvent signaler une urgence."),
("Présentation variable","Les symptômes peuvent être atypiques, notamment chez certaines personnes âgées ou diabétiques."),
("Alerte","Arrêtez l'effort, installez la personne confortablement et appelez les secours.")],
["Toute douleur thoracique inhabituelle mérite une évaluation urgente.","N'administrez pas de médicament sans consigne.","Surveillez l'évolution."]),
("Convulsions et troubles neurologiques","Protéger la personne et éviter les gestes dangereux.",
[("Pendant la crise","Écartez les objets dangereux et protégez la tête sans immobiliser les mouvements."),
("À éviter","Ne retenez pas la personne et ne mettez rien dans sa bouche."),
("Après la crise","Surveillez la respiration et demandez une aide médicale, particulièrement si la crise dure, se répète ou survient pour la première fois.")],
["Ne mettez rien dans la bouche.","Ne bloquez pas les mouvements.","Chronométrez la crise et alertez."])],
"quiz":[
("Quel signe peut évoquer un AVC ?",["Trouble soudain de la parole","Une égratignure ancienne","Une fatigue après sport"],0,"Un trouble soudain de la parole est un signe d'alerte."),
("Que noter en cas de suspicion d'AVC ?",["L'heure de début des signes","La marque des vêtements","Le repas de la veille uniquement"],0,"L'heure de début aide les équipes médicales."),
("Pendant une convulsion, il faut :",["Mettre un objet dans la bouche","Retenir les membres","Écarter les dangers et protéger la tête"],2,"Ne retenez pas la personne et ne placez rien dans sa bouche.") ]},
{
"n":9,"titre":"Fractures, traumatismes et blessures de la tête","domaine":"secours","diff":"intermediaire","duree":50,
"desc":"Repérer les traumatismes sérieux et limiter les manipulations en attendant les professionnels.",
"lessons":[
("Reconnaître un traumatisme","Comprendre les circonstances et les signes de gravité.",
[("Circonstances","Une chute importante, un choc violent ou un accident de circulation peuvent causer des lésions internes."),
("Signes visibles","Douleur intense, déformation, saignement ou impossibilité d'utiliser un membre nécessitent une évaluation."),
("Traumatisme crânien","Confusion, vomissements, somnolence ou perte de connaissance après un choc imposent une aide urgente.")],
["Les lésions ne sont pas toujours visibles.","Transmettez les circonstances.","Alertez devant les signes neurologiques."]),
("Protéger sans déplacer inutilement","Éviter les gestes qui pourraient aggraver une blessure.",
[("Immobilité","Évitez les mouvements inutiles, surtout si le cou ou le dos peut être atteint."),
("Déplacement","Ne déplacez la personne que si un danger immédiat l'exige."),
("Confort et surveillance","Rassurez la personne, surveillez son état et attendez les secours.")],
["Ne réalignez pas un os.","Ne testez pas la mobilité du cou.","Évitez les déplacements inutiles."]),
("Transmission et suivi","Préparer une prise en charge efficace.",
[("Informations","Indiquez le mécanisme, l'heure, les symptômes et l'évolution."),
("Protection thermique","Protégez la personne du froid ou de la chaleur sans gêner sa respiration."),
("Confidentialité","Ne diffusez pas d'image ni d'identité de la victime.")],
["Décrivez les faits sans diagnostic.","Préservez la dignité.","Suivez les consignes médicales."])],
"quiz":[
("Après un choc avec suspicion de blessure au cou, il faut :",["Tester le cou","Éviter les mouvements et alerter","Faire marcher la personne"],1,"Les mouvements inutiles peuvent aggraver certaines lésions."),
("Que faire devant un os possiblement fracturé ?",["Le remettre en place","Éviter les manipulations et demander de l'aide","Faire bouger le membre"],1,"La réduction d'une fracture relève de professionnels."),
("Quelle information transmettre ?",["Le mécanisme et l'heure de l'accident","Une supposition","Une rumeur"],0,"Les circonstances et les faits observés sont utiles.") ]},
{
"n":10,"titre":"Premiers secours chez l'enfant et le nourrisson","domaine":"secours","diff":"avance","duree":55,
"desc":"Identifier les urgences pédiatriques et comprendre pourquoi les gestes dépendent de l'âge.",
"lessons":[
("Particularités de l'enfant","Comprendre les différences de communication et d'observation.",
[("Observer","L'enfant peut exprimer difficilement la douleur ou la gêne. Observez son comportement et sa respiration."),
("Âge et poids","Les gestes, dispositifs et traitements dépendent de l'âge et du poids."),
("Alerte","Une difficulté respiratoire, une altération de la conscience ou une aggravation rapide impose une aide urgente.")],
["Précisez l'âge de l'enfant.","Ne transposez pas automatiquement les gestes adultes.","Alertez tôt."]),
("Urgences fréquentes","Reconnaître les situations pédiatriques préoccupantes.",
[("Fièvre et convulsions","Une convulsion, une raideur inhabituelle, une difficulté respiratoire ou un enfant très abattu nécessite une évaluation urgente."),
("Étouffement","Les techniques de désobstruction sont spécifiques au nourrisson et doivent être apprises en formation pratique."),
("Brûlures et intoxications","Éloignez le danger sans vous exposer et contactez rapidement les services de santé.")],
["Ne donnez pas de médicament sans avis adapté.","Gardez les emballages en cas d'intoxication.","Surveillez la respiration et la conscience."]),
("Prévention et environnement sûr","Réduire les accidents chez les jeunes enfants.",
[("Maison","Sécurisez fenêtres, escaliers, prises, produits ménagers et médicaments."),
("Repas et jeux","Adaptez les jouets à l'âge et surveillez les repas."),
("Supervision","La surveillance active et une formation des adultes réduisent les risques.")],
["Rangez produits et médicaments.","Choisissez des jouets adaptés.","Formez les personnes qui gardent l'enfant."])],
"quiz":[
("Les gestes de secours pour nourrisson sont-ils identiques à ceux de l'adulte ?",["Oui","Non, ils sont spécifiques","Seulement la nuit"],1,"Les gestes pédiatriques nécessitent une formation spécifique."),
("Quel signe chez un enfant exige une aide urgente ?",["Difficulté respiratoire","Un jeu bruyant","Une faim habituelle"],0,"Une difficulté respiratoire est une urgence."),
("Comment prévenir les intoxications domestiques ?",["Transvaser les produits","Garder les produits étiquetés hors de portée","Mélanger les produits"],1,"Conservez les produits dans leur emballage d'origine et hors de portée.") ]},
{
"n":11,"titre":"Premiers secours aux personnes âgées et vulnérables","domaine":"secours","diff":"intermediaire","duree":45,
"desc":"Adapter l'observation, la communication et la protection aux besoins des personnes vulnérables.",
"lessons":[
("Repérer les changements inhabituels","Reconnaître les signes qui peuvent masquer une urgence.",
[("Changement soudain","Une confusion soudaine, une faiblesse nouvelle ou une chute peuvent signaler une urgence."),
("Médicaments","Ne modifiez jamais un traitement et ne donnez pas de médicament sans consigne professionnelle."),
("Communication","Parlez calmement, vérifiez que la personne comprend et respectez son rythme.")],
["Un changement soudain mérite attention.","Ne modifiez pas les traitements.","Respectez l'autonomie."]),
("Chutes et fragilité","Prévenir les blessures et organiser une aide adaptée.",
[("Après une chute","Ne relevez pas automatiquement la personne. Recherchez douleur, choc à la tête et signes de gravité."),
("Environnement","Éclairez les passages, retirez les obstacles et sécurisez les tapis."),
("Aides techniques","Respectez l'usage des cannes, déambulateurs et appareils auditifs.")],
["Ne forcez pas le relevage.","Recherchez les signes de traumatisme.","Prévenez les chutes."]),
("Dignité et accompagnement","Préserver la personne et transmettre les besoins.",
[("Consentement","Expliquez ce que vous proposez et demandez l'accord de la personne quand elle peut le donner."),
("Confidentialité","Ne partagez pas ses informations personnelles sans nécessité légitime."),
("Réseau d'aide","Identifiez à l'avance les proches et structures de santé à contacter.")],
["Respectez la dignité et le consentement.","Protégez les données personnelles.","Préparez les contacts utiles."])],
"quiz":[
("Une confusion soudaine chez une personne âgée doit être :",["Ignorée","Prise au sérieux et évaluée rapidement","Traitée par un médicament choisi au hasard"],1,"Un changement brutal peut révéler une urgence médicale."),
("Après une chute, faut-il toujours relever immédiatement la personne ?",["Oui","Non, il faut d'abord rechercher les signes de gravité","Seulement si elle le demande"],1,"Un relevage précipité peut aggraver une blessure."),
("Quel principe guide l'accompagnement ?",["Respect de la dignité et du consentement","Décider sans expliquer","Publier son état"],0,"La personne doit être informée et respectée.") ]},
{
"n":12,"titre":"Urgences pendant la grossesse et après l'accouchement","domaine":"secours","diff":"avance","duree":45,
"desc":"Reconnaître les signes d'alerte maternels et orienter sans retarder l'accès aux soins.",
"lessons":[
("Signes d'alerte pendant la grossesse","Identifier les symptômes nécessitant un avis médical urgent.",
[("Saignement","Tout saignement important pendant la grossesse doit être évalué rapidement."),
("Douleur et symptômes","Douleur abdominale intense, convulsions, céphalée sévère ou troubles visuels imposent une prise en charge urgente."),
("Mouvements du bébé","Une diminution inhabituelle des mouvements fœtaux doit être signalée rapidement à une structure de santé.")],
["Ne banalisez pas les signes inhabituels.","Contactez une maternité ou les secours.","Ne retardez pas l'évaluation."]),
("Urgences autour de l'accouchement","Organiser une orientation rapide et sûre.",
[("Préparation","Connaissez à l'avance le lieu d'accouchement et un moyen de transport sûr."),
("Complications","Saignement abondant, convulsions ou difficulté respiratoire sont des urgences."),
("Accompagnement","Ne réalisez pas de gestes obstétricaux invasifs. Suivez les instructions d'un professionnel.")],
["Prévoyez le transport à l'avance.","Alertez en cas de complication.","N'effectuez pas de geste invasif."]),
("Après l'accouchement","Repérer les signes de danger maternels.",
[("Hémorragie","Un saignement abondant ou un malaise après l'accouchement nécessite une aide immédiate."),
("Infection","Fièvre, douleur importante ou état général qui se dégrade nécessite une évaluation."),
("Santé mentale","Une détresse psychologique importante doit être accueillie avec sérieux et orientée vers des professionnels.")],
["Les urgences peuvent survenir après la naissance.","Soutenez sans juger.","Orientez vers des professionnels."])],
"quiz":[
("Un saignement abondant pendant la grossesse exige :",["Une attente de plusieurs jours","Une évaluation urgente","Un remède traditionnel"],1,"Un saignement important nécessite une prise en charge rapide."),
("Que faire en cas de convulsions pendant la grossesse ?",["Alerter immédiatement les secours","Donner à boire","Attendre la fin de journée"],0,"Les convulsions pendant la grossesse sont une urgence."),
("Une détresse psychologique après l'accouchement doit être :",["Moquée","Accueillie et orientée vers un professionnel","Cachée"],1,"La santé mentale maternelle nécessite écoute et soutien professionnel.") ]},
{
"n":13,"titre":"Hygiène, infections et prévention des maladies transmissibles","domaine":"prevention","diff":"intermediaire","duree":50,
"desc":"Réduire les risques de transmission et adopter des pratiques d'hygiène adaptées au contexte communautaire.",
"lessons":[
("Comprendre la transmission","Identifier les voies possibles de propagation des infections.",
[("Contact","Certaines infections se transmettent par contact direct ou indirect."),
("Air et gouttelettes","La ventilation et les mesures adaptées réduisent certains risques respiratoires."),
("Eau et aliments","L'eau non sûre et les aliments mal conservés peuvent transmettre des agents infectieux.")],
["La transmission dépend du germe.","Adaptez les mesures au risque.","Utilisez des informations sanitaires fiables."]),
("Hygiène des mains et environnement","Appliquer les mesures de base.",
[("Mains","Lavez-vous les mains aux moments essentiels avec eau et savon ou une solution adaptée."),
("Surfaces","Nettoyez les surfaces fréquemment touchées selon les recommandations sanitaires."),
("Eau et aliments","Utilisez de l'eau potable et respectez les règles de préparation et conservation des aliments.")],
["L'hygiène des mains protège la communauté.","Évitez les mélanges de produits chimiques.","Suivez les consignes locales."]),
("Protection et information communautaire","Communiquer sans stigmatiser.",
[("Équipement","Utilisez les protections recommandées pour le risque identifié."),
("Symptômes","Orientez les personnes symptomatiques vers les services de santé."),
("Rumeurs","Ne diffusez pas de fausses informations et protégez la confidentialité.")],
["Ne stigmatisez pas les malades.","Vérifiez les informations.","Orientez vers les soins."])],
"quiz":[
("Quelle pratique réduit la transmission de nombreuses infections ?",["Hygiène des mains","Partager les objets souillés","Ignorer les consignes"],0,"L'hygiène des mains est une mesure de prévention importante."),
("Comment traiter une rumeur sanitaire ?",["La partager immédiatement","Vérifier auprès d'une source sanitaire fiable","Inventer une réponse"],1,"La communication doit reposer sur des informations vérifiées."),
("Que faire devant des symptômes préoccupants ?",["Orienter vers une structure de santé","Promettre une guérison","Cacher les symptômes"],0,"Les professionnels évaluent et prennent en charge les symptômes.") ]},
{
"n":14,"titre":"Incendies, évacuation et sécurité domestique","domaine":"prevention","diff":"intermediaire","duree":45,
"desc":"Prévenir les incendies, préparer l'évacuation et éviter les interventions dangereuses.",
"lessons":[
("Prévenir les départs de feu","Repérer les causes courantes et réduire les risques.",
[("Électricité","Évitez les branchements surchargés et faites réparer les installations défectueuses par une personne qualifiée."),
("Cuisine","Ne laissez pas une cuisson sans surveillance et éloignez les matières inflammables."),
("Combustibles","Stockez les combustibles dans des conditions sûres et loin des sources de chaleur.")],
["Prévenir est plus sûr que combattre.","Faites réparer les installations défectueuses.","Surveillez les sources de chaleur."]),
("Alerte et évacuation","Préparer une sortie sûre.",
[("Donner l'alerte","Prévenez immédiatement les personnes exposées et les services compétents."),
("Sorties","Utilisez les issues sûres, n'empruntez pas l'ascenseur et ne retournez pas chercher des objets."),
("Point de rassemblement","Rejoignez un lieu extérieur convenu et signalez toute personne manquante aux secours.")],
["La vie prime sur les biens.","N'utilisez pas l'ascenseur.","Ne retournez pas dans le bâtiment."]),
("Limites de l'extinction","Comprendre quand ne pas intervenir.",
[("Petit départ de feu","N'utilisez un extincteur que si vous avez été formé, disposez d'une sortie derrière vous et que le feu est limité."),
("Fumée","Une fumée dense ou une propagation rapide impose l'évacuation."),
("Retour","Ne rentrez jamais dans un bâtiment sinistré avant l'autorisation des services compétents.")],
["N'affrontez pas un feu qui se développe.","Évacuez si la fumée progresse.","Attendez l'autorisation avant le retour."])],
"quiz":[
("Devant un incendie qui se développe, la priorité est :",["Récupérer les biens","Alerter et évacuer","Ouvrir l'ascenseur"],1,"La protection des personnes est prioritaire."),
("Après évacuation, faut-il retourner chercher un objet ?",["Oui","Non","Seulement seul"],1,"Ne retournez jamais dans un bâtiment en feu."),
("Qui doit utiliser un extincteur ?",["Toute personne sans formation","Une personne formée, si la situation reste sûre","Un enfant"],1,"L'extinction n'est envisageable que dans des conditions de sécurité strictes.") ]},
{
"n":15,"titre":"Accidents de circulation et sécurité routière","domaine":"prevention","diff":"intermediaire","duree":55,
"desc":"Prévenir les accidents de route et sécuriser une scène avant de porter assistance.",
"lessons":[
("Prévenir les collisions","Adopter des comportements de mobilité plus sûrs.",
[("Visibilité","Portez des équipements visibles la nuit et utilisez les passages prévus."),
("Vitesse et distance","Adaptez la vitesse aux conditions et gardez une distance de sécurité."),
("Protection","Utilisez les dispositifs de retenue adaptés et le casque homologué à moto.")],
["La vitesse augmente la gravité des accidents.","Le casque protège.","Restez visible."]),
("Sécuriser une scène routière","Éviter le suraccident.",
[("Observer","Repérez circulation, incendie, carburant, électricité et autres dangers."),
("Alerter","Appelez les secours et indiquez le lieu précis, le nombre de victimes et les risques."),
("Ne pas déplacer","Ne déplacez pas les blessés sauf danger immédiat ou consigne des secours.")],
["Ne vous placez pas dans la circulation.","Alertez avec une localisation précise.","Évitez les déplacements inutiles."]),
("Aider et transmettre","Faciliter l'intervention des équipes.",
[("Rassurer","Parlez calmement et évitez les attroupements."),
("Surveiller","Observez la conscience et la respiration sans manipulations inutiles."),
("Transmettre","Communiquez les circonstances et les changements aux professionnels.")],
["Ne retirez pas le casque d'un motocycliste blessé sauf instruction spécialisée.","Ne donnez ni boisson ni médicament.","Respectez la victime."])],
"quiz":[
("Avant d'approcher un accident de route, il faut :",["Courir entre les voitures","Évaluer les dangers de circulation","Déplacer toutes les victimes"],1,"La sécurité de la scène évite un suraccident."),
("Quand déplacer une victime ?",["Toujours","Uniquement si un danger immédiat l'exige ou sur consigne","Pour libérer la route"],1,"Les déplacements inutiles peuvent aggraver les blessures."),
("Quelle information donner aux secours ?",["Le lieu précis et les dangers","Une rumeur","Une estimation inventée"],0,"La localisation et les risques facilitent l'intervention.") ]},
{
"n":16,"titre":"Catastrophes, inondations et préparation communautaire","domaine":"prevention","diff":"avance","duree":55,
"desc":"Préparer les ménages et communautés aux inondations, intempéries et autres événements majeurs.",
"lessons":[
("Identifier les risques locaux","Cartographier les dangers et les personnes à accompagner.",
[("Aléas","Repérez les zones inondables, pentes instables, bâtiments fragiles et voies d'évacuation."),
("Vulnérabilités","Identifiez les personnes qui peuvent avoir besoin d'une aide pour évacuer."),
("Alertes","Suivez les informations des autorités et les consignes locales vérifiées.")],
["Connaissez les risques du quartier.","Préparez les personnes vulnérables.","Suivez les alertes officielles."]),
("Préparer un plan familial","Organiser les moyens avant l'événement.",
[("Contacts","Établissez une liste de contacts et un point de rencontre familial."),
("Sac d'urgence","Préparez eau sûre, lampe, radio, médicaments personnels et copies des documents essentiels."),
("Évacuation","Définissez des itinéraires alternatifs et les personnes chargées d'accompagner les enfants ou personnes dépendantes.")],
["Préparez avant l'alerte.","Gardez les contacts accessibles.","Adaptez le plan aux besoins du foyer."]),
("Réagir pendant et après","Réduire les risques secondaires.",
[("Inondation","Ne marchez pas et ne conduisez pas dans une eau dont la profondeur ou le courant est inconnu."),
("Électricité","Évitez les fils tombés et les installations mouillées."),
("Après l'événement","Ne réintégrez un bâtiment endommagé qu'après autorisation et signalez les dangers.")],
["Évitez les eaux en mouvement.","Ne touchez pas aux fils électriques.","Attendez l'autorisation de retour."])],
"quiz":[
("Que faire face à une eau d'inondation en mouvement ?",["La traverser à pied","Ne pas s'y engager et suivre les consignes","Y conduire lentement"],1,"La profondeur et le courant sont difficiles à évaluer."),
("Quand préparer un sac d'urgence ?",["Avant l'événement","Après l'évacuation uniquement","Jamais"],0,"La préparation préalable facilite une évacuation rapide."),
("Après un sinistre, quand réintégrer un bâtiment ?",["Dès que la pluie cesse","Après autorisation des services compétents","Quand un voisin entre"],1,"Un bâtiment peut rester dangereux après l'événement.") ]},
{
"n":17,"titre":"Sécurité au travail, écoles et lieux publics","domaine":"prevention","diff":"debutant","duree":45,
"desc":"Installer une culture de prévention et des réflexes de sécurité dans les établissements.",
"lessons":[
("Repérer les dangers d'un établissement","Observer les risques dans les espaces collectifs.",
[("Circulation","Gardez les escaliers, couloirs et sorties libres."),
("Équipements","Signalez les prises endommagées, machines défectueuses et produits mal stockés."),
("Signalisation","Rendez les consignes, sorties et points de rassemblement visibles.")],
["Les sorties doivent rester libres.","Signalez les anomalies.","La prévention est collective."]),
("Organiser les rôles","Préparer une réponse coordonnée.",
[("Responsables","Identifiez les personnes chargées de l'alerte et de l'évacuation."),
("Exercices","Organisez des exercices adaptés et annoncés selon les règles locales."),
("Registre","Notez les incidents et mesures correctives sans exposer les données personnelles.")],
["Les rôles doivent être connus.","Les exercices renforcent les réflexes.","Tirez des leçons des incidents."]),
("Protéger les publics","Adapter les consignes aux besoins.",
[("Accessibilité","Prévoyez des solutions pour les personnes à mobilité réduite."),
("Enfants","Expliquez les consignes dans un langage adapté à l'âge."),
("Communication","Utilisez des consignes courtes, visibles et multilingues.")],
["Pensez à l'accessibilité.","Adaptez le langage.","Vérifiez la compréhension."])],
"quiz":[
("Que faut-il faire des sorties de secours ?",["Les utiliser comme stockage","Les garder libres et accessibles","Les verrouiller"],1,"Les sorties doivent rester accessibles."),
("Pourquoi organiser des exercices ?",["Pour apprendre les itinéraires et rôles","Pour effrayer les participants","Pour éviter les contrôles"],0,"Les exercices aident à connaître les procédures."),
("Une consigne de sécurité efficace doit être :",["Complexe","Claire et adaptée au public","Cachée"],1,"Une consigne claire est plus facile à appliquer.") ]},
{
"n":18,"titre":"Secours psychologiques et accompagnement après un choc","domaine":"secours","diff":"intermediaire","duree":50,
"desc":"Apporter une écoute respectueuse et orienter vers un soutien adapté sans se substituer aux professionnels.",
"lessons":[
("Comprendre les réactions au stress","Reconnaître des réactions possibles après un événement difficile.",
[("Réactions","Peur, agitation, silence, confusion ou tristesse peuvent apparaître après un choc."),
("Variabilité","Les réactions diffèrent selon les personnes et ne suivent pas toutes le même rythme."),
("Sécurité","Vérifiez d'abord les besoins immédiats, la sécurité et les urgences médicales.")],
["Écoutez sans juger.","Chaque personne réagit différemment.","La sécurité reste prioritaire."]),
("Écoute et soutien de base","Communiquer avec respect et simplicité.",
[("Présence","Présentez-vous, demandez ce dont la personne a besoin et écoutez sans forcer le récit."),
("Besoins pratiques","Aidez à retrouver des proches, de l'eau sûre ou un lieu calme si cela est possible."),
("Limites","Ne promettez pas de solution et ne posez pas de diagnostic psychologique.")],
["Ne forcez pas la personne à parler.","Respectez ses choix.","Ne posez pas de diagnostic."]),
("Orienter et protéger","Identifier les situations nécessitant un soutien spécialisé.",
[("Danger immédiat","En cas de risque de suicide, violence ou incapacité à se protéger, cherchez immédiatement une aide professionnelle."),
("Confidentialité","Partagez uniquement les informations nécessaires à la protection et à l'orientation."),
("Suivi","Aidez la personne à identifier un proche de confiance ou un service de soutien.")],
["Prenez au sérieux les signes de danger.","Orientez vers un professionnel.","Protégez la confidentialité."])],
"quiz":[
("Quelle attitude est recommandée ?",["Écouter sans juger","Forcer le récit","Minimiser la peur"],0,"L'écoute respectueuse soutient la personne."),
("Faut-il poser un diagnostic psychologique ?",["Oui, sans formation","Non, orienter vers un professionnel","Toujours"],1,"Le diagnostic relève de professionnels qualifiés."),
("Un risque immédiat d'automutilation nécessite :",["Une aide professionnelle urgente","Le silence","Une publication sur les réseaux"],0,"Tout risque immédiat doit être pris au sérieux.") ]},
]

class Command(BaseCommand):
    help = "Ajoute les 15 parcours complémentaires (n° 4 à 18) du catalogue Secours RDC."

    @transaction.atomic
    def handle(self, *args, **options):
        created_levels = created_steps = created_questions = 0
        for item in CATALOGUE:
            level, created = NiveauFormation.objects.get_or_create(
                numero=item["n"],
                defaults={
                    "titre": item["titre"], "description": item["desc"],
                    "domaine": item["domaine"], "difficulte": item["diff"],
                    "seuil_reussite": 80,
                    "duree_minutes": item["duree"],
                    "sources": "Base pédagogique Secours RDC ; revue clinique, réglementaire et locale obligatoire avant publication.",
                },
            )
            if created:
                created_levels += 1
            if level.statut != "brouillon":
                self.stdout.write(self.style.WARNING(f"Parcours {level.numero} conservé : déjà en revue ou publié."))
                continue
            level.titre, level.description = item["titre"], item["desc"]
            level.domaine, level.difficulte = item["domaine"], item["diff"]
            level.duree_minutes = item["duree"]
            level.sources = "Base pédagogique Secours RDC ; revue clinique, réglementaire et locale obligatoire avant publication."
            level.save()
            for index, lesson in enumerate(item["lessons"], 1):
                title, objective, sections, points = lesson
                step, made = EtapeNiveau.objects.get_or_create(
                    niveau=level, numero=index,
                    defaults={"titre": title, "type_etape": "lecon"},
                )
                if step.statut != "brouillon":
                    continue
                if made:
                    created_steps += 1
                step.titre, step.type_etape = title, "lecon"
                step.objectifs = objective
                step.contenu = construire_contenu_pedagogique(\n                    level, title, [objective], sections, points\n                )
                step.points_cles = "\n".join(points)
                step.sources = "Base pédagogique introductive Secours RDC ; validation spécialisée requise."
                step.save()
                for order, (heading, body) in enumerate(sections, 1):
                    SectionLecon.objects.update_or_create(
                        etape=step, ordre=order,
                        defaults={"titre": heading, "texte": body},
                    )
            quiz, made = EtapeNiveau.objects.get_or_create(
                niveau=level, numero=4,
                defaults={"titre": "Évaluation des acquis", "type_etape": "quiz"},
            )
            if quiz.statut == "brouillon":
                if made:
                    created_steps += 1
                quiz.titre, quiz.type_etape = "Évaluation des acquis", "quiz"
                quiz.sources = "Questions de contrôle pédagogique ; revue spécialisée requise."
                quiz.save()
                for question, options, answer, explanation in item["quiz"]:
                    _, made_question = QuestionQuiz.objects.get_or_create(
                        etape=quiz, question=question,
                        defaults={"options": options, "bonne_reponse": answer, "explication": explanation},
                    )
                    created_questions += int(made_question)
        self.stdout.write(self.style.SUCCESS(
            f"Catalogue complémentaire prêt : {created_levels} parcours, "
            f"{created_steps} étapes et {created_questions} questions créées. "
            "Tous les contenus restent en brouillon jusqu'à validation."
        ))
