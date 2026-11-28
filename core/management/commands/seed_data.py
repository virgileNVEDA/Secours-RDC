"""Donnees de depart : langues, categories, guides (IFRC), niveaux, quiz, structures."""
from django.core.management.base import BaseCommand
from core.models import (Langue, CategorieUrgence, GuidePremiersSecours,
                         NiveauFormation, EtapeNiveau, QuestionQuiz, StructureSante)

IFRC = "IFRC, International First Aid, Resuscitation and Education Guidelines 2020"

GUIDES = [
    ("Brulure", "brulure,brule,brulee,feu,eau chaude,bouillante,braises,braiser",
     "Que faire en cas de brulure",
     ["Eloignez la personne de la source de chaleur.",
      "Refroidissez la brulure sous l'eau courante fraiche 10 a 20 minutes.",
      "Retirez bijoux et vetements qui ne collent pas a la peau.",
      "Ne percez JAMAIS les cloques.",
      "Ne mettez ni beurre, ni huile, ni pate de dent.",
      "Couvrez avec un linge propre ou un film plastique propre.",
      "Consultez vite si la brulure est grande, ou au visage, mains, pieds ou parties privees."],
     "Brulure etendue, visage, mains, pieds, gorge, ou personne tres jeune/tres agee : consultez en urgence."),
    ("Saignement", "saigne,saignement,plaie,coup,coupure,sang,saigne abondamment",
     "Que faire face a un saignement",
     ["Lavez-vous les mains ou protegez-les avec un linge.",
      "Comprimez la plaie avec un linge propre ou un bandage.",
      "Maintenez la pression sans relacher.",
      "Si possible, surélevez le membre blesse au-dessus du coeur.",
      "Si le sang traverse, ajoutez des linges SANS enlever les premiers.",
      "Ne retirez jamais un objet plante : stabilisez-le.",
      "Appelez de l'aide ou transportez vers une structure de sante."],
     "Saignement qui ne s'arrete pas apres 10 minutes de pression, objet plante, ou grande plaie : urgence."),
    ("Etouffement", "s'etouffe,etouffe,touffe,mach bloquee,respire plus,aliment coince",
     "Personne qui s'etouffe",
     ["Si la personne tousse encore : encouragez-la a tousser, ne rien faire d'autre.",
      "Si elle ne peut plus tousser ni parler : penchez-la en avant, donnez 5 claques dans le dos.",
      "Puis 5 pressions abdominales (manoeuvre de Heimlich).",
      "Repetez claques et pressions jusqu'a degagement.",
      "Si la personne s'evanouit : allongez-la et commencez la reanimation si elle ne respire pas.",
      "Transportez vers une structure de sante meme apres degagement."],
     "Enfant de moins de 1 an ou personne inconsciente : ne faites pas la manoeuvre de Heimlich, consultez en urgence."),
    ("Malaise", "malaise,evanouissement,evanouie,pale,vertige,tourne,tombe,faibli",
     "Malaise ou evanouissement",
     ["Allongez la personne sur le dos.",
      "Surélevez les jambes d'environ 30 cm.",
      "Deboutonnez les vetements serres et assurez de l'air.",
      "Si la personne reprend conscience : laissez reposer 10 minutes avant de se lever.",
      "Si elle ne reprend pas conscience en 1 minute : appelez de l'aide, verifiez la respiration.",
      "Si elle ne respire pas : commencez la reanimation."],
     "Perte de conscience > 1 minute, blessure a la tete, femme enceinte, ou douleur a la poitrine : urgence."),
    ("Fracture", "os casse,fracture,entorse,chute,accident,moto,voiture,jambe cassee,blesse",
     "Chute, accident, os casse",
     ["Securisez la zone avant d'approcher (moto, voiture, electricite).",
      "Ne deplacez la personne que si le danger persiste.",
      "Immobilisez le membre blesse avec des branchages ou un tissu.",
      "Appliquez du froid enveloppe sur une entorse.",
      "Ne remettez JAMAIS un os en place vous-meme.",
      "Couvrez les plaies avec un linge propre.",
      "Transportez vers une structure de sante rapidement."],
     "Douleur forte, deformite, personne inconsciente, ou suspicion de blessure au dos/cou : ne bougez pas, appelez de l'aide."),
    ("Noyade", "noyade,noye,piscine,riviere,tombe dans l'eau",
     "Personne retiree de l'eau",
     ["Appelez de l'aide immediatement.",
      "Allongez la personne sur le dos.",
      "Si elle ne respire pas : commencez la reanimation (30 compressions, 2 insufflations).",
      "Continuez sans vous arreter jusqu'a l'arrivee de l'aide ou le retour de la respiration.",
      "Couvrez-la pour garder la chaleur."],
     "Toute personnee sauvee de la noyade doit etre vue par un professionnel, meme si elle semble bien."),
    ("Intoxication", "empoisonne,intoxication,produit,chimique,vomit,mange",
     "Intoxication ou empoisonnement",
     ["Eloignez la personne du produit (fumee, produit menager, boisson).",
      "Ne faites PAS boire ni vomir la personne.",
      "Gardez le flacon ou le produit pour montrer au personnel de sante.",
      "Si inconsciente mais qui respire : mettez-la sur le cote (position laterale de securite).",
      "Transportez vers une structure de sante avec le produit."],
     "Difficulte a respirer, inconscience, ou enfant intoxique : urgence absolue."),
    ("Piqure", "pique,scorpion,serpent,morsure,gonflement,abeille",
     "Piqure ou morsure",
     ["Eloignez la personne de l'animal ou de l'insecte.",
      "Pour une piqure d'insecte : retirez le dard en grattant, appliquez du froid.",
      "Pour un serpent ou scorpion : immobilisez le membre, gardez la personne calme et immobile.",
      "Ne coupez PAS la plaie et n'aspirez pas le venin.",
      "Transportez vers une structure de sante rapidement."],
     "Morsure de serpent, scorpion, ou gonflement important/difficulte a respirer : urgence."),
]

NIVEAUX = [
    ("Prévention et sécurité au quotidien",
     "Identifier les dangers courants et adopter les bons reflexes pour eviter les accidents.",
     ["Reconnaître les situations dangereuses", "Prévention des accidents domestiques",
      "Dangers électriques et incendies", "Évaluation du niveau"]),
    ("Gestes essentiels de premiers secours",
     "Apprendre les premiers gestes avant l'arrivee d'une aide professionnelle.",
     ["Reconnaître une personne en difficulté", "Évanouissement et malaise",
      "Plaies et saignements", "Évaluation du niveau"]),
    ("Situations d'urgence",
     "Savoir reconnaitre et gerer les premieres minutes de differentes situations d'urgence.",
     ["Brûlures", "Étouffement", "Accidents et traumatismes", "Évaluation du niveau"]),
    ("Mises en situation",
     "Tester ses connaissances a travers des scenarios proches du quotidien.",
     ["Analyser une situation", "Choisir les bons gestes", "Scénario interactif", "Évaluation finale"]),
]

QUIZ = [
    ("Que fait-on EN PREMIER en cas de brûlure ?",
     ["Mettre du beurre", "Refroidir sous l'eau courante fraîche",
      "Percer les cloques", "Gratter la peau"], 1,
     "L'eau courante fraîche stoppe la propagation de la chaleur."),
    ("Une personne saigne abondamment. Votre geste principal ?",
     ["Comprimer avec un linge propre", "Mettre du sel", "Laver la plaie à l'alcool", "Attendre que ça s'arrête"], 0,
     "La compression directe est le geste qui sauve."),
    ("Un enfant s'étouffe et tousse encore fort. Vous...",
     ["Lui donnez de l'eau", "Lui mettez le doigt dans la bouche",
      "L'encouragez à tousser", "Le faites sauter"], 2,
     "Tant qu'il tousse, la toux expulse l'objet."),
    ("Une personne s'évanouit. Vous l'allongez...",
     ["Sur le ventre", "Sur le dos, jambes surélevées",
      "Assise, tête penchée", "Ne touchez pas"], 1,
     "Allongé, le sang revient vers le cerveau."),
    ("Vous voyez un serpent mordre quelqu'un. Vous...",
     ["Coupez la plaie et aspirez", "Immobilisez le membre et transportez",
      "Mettez un garrot", "Donnez de l'alcool"], 1,
     "Immobiliser ralentit la diffusion du venin."),
]

STRUCTURES = [
    ("Hôpital du Cinquantenaire", "hopital", "Kinshasa", "Kinshasa", "Limete", -4.3309, 15.3200, True),
    ("Hôpital Biamba Marie Mutombo", "hopital", "Kinshasa", "Kinshasa", "Ngaliema", -4.3896, 15.3834, True),
    ("Hôpital Mama Yemo", "hopital", "Kinshasa", "Kinshasa", "Kasa-Vubu", -4.3853, 15.3828, True),
    ("Cliniques Universitaires de Kinshasa", "hopital", "Kinshasa", "Kinshasa", "Lemba", -4.4009, 15.2917, True),
    ("Hôpital Ngaliema", "hopital", "Kinshasa", "Kinshasa", "Ngaliema", -4.4092, 15.2890, True),
    ("Hôpital Goma", "hopital", "Nord-Kivu", "Goma", "", -1.6778, 29.2286, True),
    ("HEAL Africa", "hopital", "Nord-Kivu", "Goma", "", -1.6586, 29.2245, True),
    ("Centre de santé Kisantu", "centre", "Kongo-Central", "Kisantu", "", -5.1320, 15.0960, False),
]

class Command(BaseCommand):
    help = "Charge les donnees de depart (guides IFRC, niveaux, quiz, structures)."

    def handle(self, *args, **options):
        for code, nom in [("fr", "Français"), ("ln", "Lingala"), ("sw", "Kiswahili"),
                          ("lua", "Tshiluba"), ("kg", "Kikongo")]:
            Langue.objects.get_or_create(code=code, defaults={"nom": nom})
        fr = Langue.objects.get(code="fr")

        for nom, mots, titre, etapes, alerte in GUIDES:
            cat, _ = CategorieUrgence.objects.get_or_create(nom=nom, defaults={"mots_cles": mots})
            GuidePremiersSecours.objects.get_or_create(
                categorie=cat, langue=fr, titre=titre,
                defaults={"etapes": etapes, "signes_alerte": alerte, "source_reference": IFRC})

        for i, (titre, desc, etapes) in enumerate(NIVEAUX, start=1):
            niv, _ = NiveauFormation.objects.get_or_create(
                numero=i, defaults={"titre": titre, "description": desc, "domaine": "prevention" if i == 1 else "secours"})
            for j, et in enumerate(etapes, start=1):
                type_etape = "quiz" if "évaluation" in et.lower() else "lecon"
                EtapeNiveau.objects.get_or_create(
                    niveau=niv, numero=j,
                    defaults={"titre": et, "type_etape": type_etape,
                              "contenu": "", "statut": "brouillon"})

        eval_etape = EtapeNiveau.objects.filter(type_etape="quiz").first()
        for q, opts, bonne, expl in QUIZ:
            QuestionQuiz.objects.get_or_create(
                etape=eval_etape, question=q,
                defaults={"options": opts, "bonne_reponse": bonne, "explication": expl})

        for nom, typ, prov, ville, quart, lat, lng, h24 in STRUCTURES:
            StructureSante.objects.get_or_create(
                nom=nom, ville=ville,
                defaults={"type_structure": typ, "province": prov, "quartier": quart,
                          "latitude": lat, "longitude": lng, "ouvert_24h": h24})

        self.stdout.write(self.style.SUCCESS("Donnees chargees avec succes."))
