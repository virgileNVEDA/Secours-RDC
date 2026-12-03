from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from .content_storage import pedagogical_storage
import uuid


STATUTS_CONTENU = [("brouillon", "Brouillon"), ("revue", "En revue"), ("approuve", "Approuvé en interne"), ("publie", "Publié")]
DOMAINES = [("prevention", "Prévention des risques"), ("secours", "Premiers secours")]


class ContenuEditorial(models.Model):
    statut = models.CharField(max_length=12, choices=STATUTS_CONTENU, default="brouillon")
    sources = models.TextField(blank=True, help_text="Références précises ; aucune référence ne vaut agrément.")
    auteur = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="%(class)s_rediges")
    approuve_par = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="%(class)s_approuves")
    cree_le = models.DateTimeField('Ajout ou import dans le suivi éditorial', auto_now_add=True, null=True, blank=True)
    modifie_le = models.DateTimeField('Dernière mise à jour du suivi', auto_now=True, null=True, blank=True)
    soumis_le = models.DateTimeField(null=True, blank=True)
    approuve_le = models.DateTimeField(null=True, blank=True)
    publie_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from .services.editorial import invalider, champs_editoriaux
        ancien = type(self).objects.filter(pk=self.pk).first() if self.pk else None
        if ancien:
            changement = any(getattr(ancien, f) != getattr(self, f) for f in champs_editoriaux(self))
            if changement or (self.statut == 'brouillon' and ancien.statut != 'brouillon'):
                invalider(self, persister=False)
                # Une modification partielle doit aussi retirer l'approbation en base.
                kwargs.pop('update_fields', None)
            elif self.statut != ancien.statut:
                raise ValidationError("Utilisez les actions de revue, d’approbation et de publication.")
            for f in ['approuve_par_id', 'soumis_le', 'approuve_le', 'publie_le']:
                if self.statut != 'brouillon':
                    setattr(self, f, getattr(ancien, f))
        elif self.statut != 'brouillon':
            raise ValidationError("Un nouveau contenu commence en brouillon.")
        super().save(*args, **kwargs)
        if ancien and ancien.statut != 'brouillon' and self.statut == 'brouillon':
            EvenementEditorial.objects.create(type_contenu=self._meta.model_name, objet_id=self.pk,
                avant=ancien.statut, apres='brouillon', note='Modification : nouvelle revue nécessaire.')


class Langue(models.Model):
    """Langues nationales : fr, ln (Lingala), sw (Swahili), lua, kg."""
    code = models.CharField(max_length=5, unique=True)
    nom = models.CharField(max_length=50)

    def __str__(self):
        return self.nom


class CategorieUrgence(models.Model):
    nom = models.CharField(max_length=100)
    mots_cles = models.TextField(help_text="Mots-cles separes par des virgules")
    description = models.TextField(blank=True)

    def __str__(self):
        return self.nom


class GuidePremiersSecours(models.Model):
    """Guide du prototype ; une source déclarée ne prouve pas sa validation médicale."""
    categorie = models.ForeignKey(CategorieUrgence, related_name="guides", on_delete=models.CASCADE)
    langue = models.ForeignKey(Langue, null=True, blank=True, on_delete=models.SET_NULL)
    titre = models.CharField(max_length=200)
    etapes = models.JSONField(default=list)          # liste ordonnee d'etapes simples
    signes_alerte = models.TextField(blank=True)     # quand consulter d'urgence
    source_reference = models.CharField(max_length=255)
    actif = models.BooleanField(default=True)
    maj_le = models.DateField(auto_now=True)

    def __str__(self):
        return self.titre


class MessageConversation(models.Model):
    TYPES = [("texte", "Texte"), ("image", "Image"), ("audio", "Audio"), ("mixte", "Mixte")]
    session_id = models.CharField(max_length=64, db_index=True)
    utilisateur = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    type_message = models.CharField(max_length=10, choices=TYPES, default="texte")
    texte = models.TextField(blank=True)
    image = models.ImageField(upload_to="urgences/", null=True, blank=True)
    audio = models.FileField(upload_to="audio/", null=True, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    reponse_ia = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return "%s - %s" % (self.type_message, self.date)


class NiveauFormation(ContenuEditorial):
    numero = models.PositiveSmallIntegerField(unique=True)
    titre = models.CharField(max_length=200)
    description = models.TextField()
    seuil_reussite = models.PositiveSmallIntegerField(default=80, validators=[MinValueValidator(1), MaxValueValidator(100)])
    domaine = models.CharField(max_length=15, choices=DOMAINES, default="prevention")
    difficulte = models.CharField(max_length=20, choices=[('debutant', 'Débutant'), ('intermediaire', 'Intermédiaire'), ('avance', 'Avancé')], default='debutant')
    duree_minutes = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    demonstration = models.BooleanField(default=False, help_text="Parcours non clinique, indépendant des prérequis du prototype.")
    illustration = models.ImageField(storage=pedagogical_storage, upload_to='formations/', blank=True)
    illustration_alt = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'formation (niveau)'
        verbose_name_plural = 'Formations'
        permissions = [('approuver_niveauformation', 'Peut approuver une formation en interne'), ('publier_niveauformation', 'Peut publier une formation')]

    def clean(self):
        if self.illustration and not self.illustration_alt.strip():
            raise ValidationError({'illustration_alt': 'Décrivez cette illustration.'})

    def __str__(self):
        return "N%s - %s" % (self.numero, self.titre)


class EtapeNiveau(ContenuEditorial):
    niveau = models.ForeignKey(NiveauFormation, related_name="etapes", on_delete=models.CASCADE)
    numero = models.PositiveSmallIntegerField()
    titre = models.CharField(max_length=200)
    type_etape = models.CharField(max_length=20, choices=[("lecon", "Lecon"), ("quiz", "Quiz")], default="lecon")
    contenu = models.TextField(blank=True)
    objectifs = models.TextField(blank=True, help_text="Un objectif par ligne.")
    points_cles = models.TextField(blank=True, help_text="Un point essentiel par ligne.")
    video = models.FileField(storage=pedagogical_storage, upload_to='videos/', blank=True, validators=[])
    video_description = models.CharField(max_length=255, blank=True)
    video_transcription = models.TextField(blank=True, help_text="Alternative textuelle à la vidéo.")

    class Meta:
        verbose_name = 'étape de formation'
        verbose_name_plural = 'Étapes de formation'
        unique_together = ("niveau", "numero")
        permissions = [('approuver_etapeniveau', 'Peut approuver une étape en interne'), ('publier_etapeniveau', 'Peut publier une étape')]

    def clean(self):
        if self.video:
            erreurs = {}
            if not self.video.name.lower().endswith(('.mp4', '.webm')):
                erreurs['video'] = 'Utilisez une vidéo MP4 ou WebM.'
            if not self.video_description.strip() or not self.video_transcription.strip():
                erreurs['video_transcription'] = 'Ajoutez une description et une transcription accessible.'
            if erreurs:
                raise ValidationError(erreurs)

    def __str__(self):
        return "%s / etape %s" % (self.niveau, self.numero)


class QuestionQuiz(models.Model):
    etape = models.ForeignKey(EtapeNiveau, related_name="questions", null=True, blank=True, on_delete=models.CASCADE)
    question = models.TextField()
    options = models.JSONField(default=list)   # ["option A", "option B", ...]
    bonne_reponse = models.PositiveSmallIntegerField(default=0)  # index dans options
    explication = models.TextField(blank=True)
    autorise_jeux = models.BooleanField(default=False, help_text='Après autorisation, republier l’évaluation et sa formation pour rendre la question disponible dans les jeux.')
    provenance = models.CharField(max_length=255, blank=True, help_text='Origine du contenu historique ; ne constitue pas une validation.')

    def clean(self):
        if not isinstance(self.options, list) or len(self.options) < 2 or not all(isinstance(o, str) and o.strip() for o in self.options):
            raise ValidationError({'options': 'Au moins deux options textuelles sont nécessaires.'})
        if self.bonne_reponse is None or not 0 <= self.bonne_reponse < len(self.options):
            raise ValidationError({'bonne_reponse': 'Choisissez un index valide (0 pour la première option).'})
        if self.etape and self.etape.type_etape != 'quiz':
            raise ValidationError({'etape': 'Une question doit appartenir à une évaluation.'})

    def __str__(self):
        return self.question[:100]


class SectionLecon(models.Model):
    etape = models.ForeignKey(EtapeNiveau, on_delete=models.CASCADE, related_name='sections')
    ordre = models.PositiveSmallIntegerField(default=1)
    titre = models.CharField(max_length=200)
    texte = models.TextField(blank=True)
    illustration = models.ImageField(storage=pedagogical_storage, upload_to='sections/', blank=True)
    illustration_alt = models.CharField(max_length=255, blank=True)
    legende = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['ordre', 'pk']
        unique_together = ('etape', 'ordre')

    def clean(self):
        erreurs = {}
        if self.illustration and not self.illustration_alt.strip():
            erreurs['illustration_alt'] = 'Ajoutez une description alternative.'
        if self.etape and self.etape.type_etape != 'lecon':
            erreurs['etape'] = 'Les sections appartiennent à une leçon.'
        if erreurs:
            raise ValidationError(erreurs)

    def __str__(self):
        return f'{self.ordre}. {self.titre}'


class EvenementEditorial(models.Model):
    type_contenu = models.CharField(max_length=40)
    objet_id = models.PositiveBigIntegerField()
    acteur = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    avant = models.CharField(max_length=12)
    apres = models.CharField(max_length=12)
    date = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-date', '-pk']


class ProgressionUtilisateur(models.Model):
    utilisateur = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE)
    session_id = models.CharField(max_length=64, db_index=True)
    etape = models.ForeignKey(EtapeNiveau, on_delete=models.CASCADE)
    termine = models.BooleanField(default=False)
    score = models.PositiveSmallIntegerField(default=0)
    date_completion = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("session_id", "etape")


class Certificat(models.Model):
    nom_complet = models.CharField(max_length=200)
    session_id = models.CharField(max_length=64, db_index=True)
    score_final = models.PositiveSmallIntegerField(default=0)
    code_verification = models.CharField(max_length=20, unique=True)
    date_obtention = models.DateTimeField(auto_now_add=True)


class StructureSante(models.Model):
    TYPES = [("hopital", "Hopital"), ("centre", "Centre de sante"), ("poste", "Poste de sante")]
    nom = models.CharField(max_length=200)
    type_structure = models.CharField(max_length=20, choices=TYPES, default="centre")
    province = models.CharField(max_length=100)
    ville = models.CharField(max_length=100)
    quartier = models.CharField(max_length=100, blank=True)
    telephone = models.CharField(max_length=30, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    ouvert_24h = models.BooleanField(default=False)

    def __str__(self):
        return self.nom


class ScoreJeu(models.Model):
    """Joueurs du jeu social '60 secondes pour sauver une vie'."""
    pseudo = models.CharField(max_length=100)
    contact = models.CharField(max_length=100, blank=True, help_text="WhatsApp / telephone")
    score = models.PositiveSmallIntegerField(default=0)
    bonnes_reponses = models.PositiveSmallIntegerField(default=0)
    date = models.DateTimeField(auto_now_add=True)


class PublicationChallenge(models.Model):
    """Challenge salubrite : avant/apres avec photos."""
    pseudo = models.CharField(max_length=100)
    quartier = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    photo_avant = models.ImageField(upload_to="challenge/")
    photo_apres = models.ImageField(upload_to="challenge/", null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)
    approuve = models.BooleanField(default=False)

    def __str__(self):
        return "%s - %s" % (self.pseudo, self.quartier)


class ScenarioJeu(ContenuEditorial):
    titre = models.CharField(max_length=200)
    description = models.TextField()
    formation = models.ForeignKey(NiveauFormation, null=True, blank=True, on_delete=models.SET_NULL)
    demonstration = models.BooleanField(default=False, help_text='Démonstration non clinique réservée aux aperçus privés.')

    class Meta:
        verbose_name = 'mise en situation'
        verbose_name_plural = 'Mises en situation'
        permissions = [('approuver_scenariojeu', 'Peut approuver un scénario en interne'), ('publier_scenariojeu', 'Peut publier un scénario')]

    def __str__(self):
        return self.titre


class NoeudScenario(models.Model):
    scenario = models.ForeignKey(ScenarioJeu, related_name='noeuds', on_delete=models.CASCADE)
    ordre = models.PositiveSmallIntegerField()
    titre = models.CharField(max_length=200)
    contexte = models.TextField()
    bilan = models.TextField(blank=True, help_text='Obligatoire pour un nœud final sans choix. Le plus petit ordre est le départ.')

    class Meta:
        ordering = ('ordre', 'pk')
        unique_together = ('scenario', 'ordre')
        verbose_name = 'étape de scénario'

    def __str__(self):
        return f'{self.scenario} / {self.ordre}. {self.titre}'


class ChoixScenario(models.Model):
    noeud = models.ForeignKey(NoeudScenario, related_name='choix', on_delete=models.CASCADE)
    ordre = models.PositiveSmallIntegerField(default=1)
    texte = models.CharField(max_length=255)
    consequence = models.TextField()
    explication = models.TextField()
    pertinent = models.BooleanField(default=False, help_text='Choix cohérent dans ce scénario pédagogique, sans qualification officielle.')
    suivant = models.ForeignKey(NoeudScenario, related_name='arrivees', on_delete=models.PROTECT)

    class Meta:
        ordering = ('ordre', 'pk')
        unique_together = ('noeud', 'ordre')
        verbose_name = 'choix de scénario'

    def clean(self):
        if self.noeud_id and self.suivant_id and self.noeud.scenario_id != self.suivant.scenario_id:
            raise ValidationError({'suivant':'L’étape suivante doit appartenir au même scénario.'})

    def __str__(self):
        return self.texte


class PartieJeu(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.CharField(max_length=64, db_index=True)
    mode = models.CharField(max_length=12, choices=[('chrono','Défi 60 secondes'),('quiz','Quiz thématique'),('scenario','Mise en situation')])
    etape = models.ForeignKey(EtapeNiveau, null=True, blank=True, on_delete=models.SET_NULL)
    scenario = models.ForeignKey(ScenarioJeu, null=True, blank=True, on_delete=models.SET_NULL)
    apercu = models.BooleanField(default=False)
    statut = models.CharField(max_length=12, default='en_cours', choices=[('en_cours','En cours'),('correction','Correction'),('terminee','Terminée'),('expiree','Temps écoulé'),('arretee','Arrêtée'),('annulee','Contenu retiré')])
    instantane = models.JSONField(default=dict, editable=False)
    position = models.PositiveSmallIntegerField(default=0)
    noeud_courant = models.CharField(max_length=32, blank=True)
    reste_ms = models.PositiveIntegerField(default=60000)
    echeance = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    cree_le = models.DateTimeField(auto_now_add=True)
    terminee_le = models.DateTimeField(null=True, blank=True)


class ReponseJeu(models.Model):
    partie = models.ForeignKey(PartieJeu, related_name='reponses', on_delete=models.CASCADE)
    numero = models.PositiveSmallIntegerField()
    choix = models.PositiveSmallIntegerField()
    correct = models.BooleanField(default=False)
    correction = models.JSONField(default=dict, editable=False)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('numero',)
        constraints = [models.UniqueConstraint(fields=['partie','numero'],name='reponse_unique_par_partie_et_numero')]


# ============================================================================
# MODIFICATION DE VIRGILE — bibliothèque de ressources pédagogiques
# Une leçon peut recevoir plusieurs supports : PDF, audio, vidéo, image ou lien.
# Le modèle est ajouté après les modèles historiques pour limiter les conflits.
# ============================================================================
class RessourcePedagogique(models.Model):
    """Support complémentaire associé à une étape de type leçon."""

    TYPES = [
        ("pdf", "Document PDF"),
        ("audio", "Audio"),
        ("video", "Vidéo complémentaire"),
        ("image", "Image"),
        ("lien", "Lien externe"),
    ]

    etape = models.ForeignKey(
        EtapeNiveau,
        related_name="ressources",
        on_delete=models.CASCADE,
    )
    type_ressource = models.CharField(max_length=12, choices=TYPES)
    titre = models.CharField(max_length=180)
    fichier = models.FileField(
        storage=pedagogical_storage,
        upload_to="ressources/",
        blank=True,
    )
    url_externe = models.URLField(blank=True)
    description = models.CharField(max_length=255, blank=True)
    ordre = models.PositiveSmallIntegerField(default=1)
    actif = models.BooleanField(default=True)
    ajoute_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["ordre", "pk"]
        verbose_name = "ressource pédagogique"
        verbose_name_plural = "Ressources pédagogiques"

    def clean(self):
        """Vérifie la cohérence entre le type déclaré et le support fourni."""
        super().clean()
        erreurs = {}

        if self.etape_id and self.etape.type_etape != "lecon":
            erreurs["etape"] = "Une ressource complémentaire doit être associée à une leçon."

        if self.type_ressource == "lien":
            if not self.url_externe:
                erreurs["url_externe"] = "Renseignez l’adresse du lien."
            if self.fichier:
                erreurs["fichier"] = "Un lien externe ne nécessite pas de fichier."
        else:
            if not self.fichier:
                erreurs["fichier"] = "Sélectionnez un fichier."
            else:
                extension = (
                    self.fichier.name.lower().rsplit(".", 1)[-1]
                    if "." in self.fichier.name
                    else ""
                )
                extensions_autorisees = {
                    "pdf": {"pdf"},
                    "audio": {"mp3", "wav", "ogg", "m4a"},
                    "video": {"mp4", "webm"},
                    "image": {"jpg", "jpeg", "png", "webp"},
                }
                autorisees = extensions_autorisees.get(self.type_ressource, set())

                if extension not in autorisees:
                    erreurs["fichier"] = (
                        "Le format du fichier ne correspond pas au type de ressource."
                    )
                elif self.fichier.size > 200 * 1024 * 1024:
                    erreurs["fichier"] = "La ressource ne peut pas dépasser 200 Mo."

        if erreurs:
            raise ValidationError(erreurs)

    def __str__(self):
        return f"{self.titre} — {self.etape}"


class TraductionContenu(models.Model):
    """Traduction éditoriale d'un objet : seuls les contenus validés sont servis au public."""
    LANGUES = [
        ("ln", "Lingala"), ("sw", "Kiswahili"),
        ("kg", "Kikongo"), ("lua", "Tshiluba"),
    ]
    STATUTS = [
        ("brouillon", "Brouillon"), ("revue", "En revue"),
        ("validee", "Validée linguistiquement"),
    ]
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField()
    langue = models.CharField(max_length=5, choices=LANGUES)
    champs = models.JSONField(default=dict, help_text="Objet JSON : titre, contenu, objectifs, points_cles, texte, question, options, explication, etc.")
    statut = models.CharField(max_length=12, choices=STATUTS, default="brouillon")
    note_revue = models.TextField(blank=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("content_type", "object_id", "langue"), name="traduction_unique_objet_langue")
        ]
        indexes = [models.Index(fields=("content_type", "object_id", "langue", "statut"))]
        verbose_name = "traduction de contenu"
        verbose_name_plural = "Traductions de contenus"

    def __str__(self):
        return f"{self.content_type} #{self.object_id} — {self.langue} ({self.statut})"
