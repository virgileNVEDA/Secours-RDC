from django.contrib import admin
from . import models
from django.contrib import messages
from django.core.exceptions import ValidationError, PermissionDenied
from django.urls import reverse
from django.utils.html import format_html
from .services.editorial import transition
from .forms import QuestionQuizForm

for m in [models.Langue, models.CategorieUrgence, models.GuidePremiersSecours,
          models.MessageConversation,
          models.ProgressionUtilisateur, models.Certificat,
          models.StructureSante, models.ScoreJeu]:
    admin.site.register(m)


class EditorialAdmin(admin.ModelAdmin):
    readonly_fields = ('statut', 'auteur', 'approuve_par', 'cree_le', 'modifie_le', 'soumis_le', 'approuve_le', 'publie_le', 'apercu')
    actions = ('soumettre', 'approuver', 'publier', 'retirer')

    def save_model(self, request, obj, form, change):
        if not obj.auteur_id:
            obj.auteur = request.user
        super().save_model(request, obj, form, change)

    def has_approuver_permission(self, request):
        return request.user.has_perm(f'core.approuver_{self.model._meta.model_name}') and self.has_change_permission(request)

    def has_publier_permission(self, request):
        return request.user.has_perm(f'core.publier_{self.model._meta.model_name}') and self.has_change_permission(request)

    def appliquer(self, request, queryset, statut):
        compteur = 0
        for obj in queryset:
            try:
                transition(obj, statut, request.user)
                compteur += 1
            except ValidationError as erreur:
                self.message_user(request, f'{obj} : {" ".join(erreur.messages)}', messages.ERROR)
            except PermissionDenied:
                self.message_user(request, 'Permission insuffisante pour cette transition.', messages.ERROR)
        if compteur:
            self.message_user(request, f'{compteur} contenu(s) : transition effectuée. Approbation interne uniquement.', messages.SUCCESS)

    @admin.action(description='Soumettre à la revue', permissions=['change'])
    def soumettre(self, request, queryset):
        self.appliquer(request, queryset, 'revue')

    @admin.action(description='Approuver en interne après revue', permissions=['approuver'])
    def approuver(self, request, queryset):
        self.appliquer(request, queryset, 'approuve')

    @admin.action(description='Publier les contenus approuvés', permissions=['publier'])
    def publier(self, request, queryset):
        self.appliquer(request, queryset, 'publie')

    @admin.action(description='Retirer de publication / remettre en brouillon', permissions=['change'])
    def retirer(self, request, queryset):
        self.appliquer(request, queryset, 'brouillon')

    @admin.display(description='Aperçu privé, sans progression')
    def apercu(self, obj):
        if not obj.pk:
            return 'Enregistrez le contenu avant de le prévisualiser.'
        route = 'apercu_scenario' if isinstance(obj,models.ScenarioJeu) else ('apercu_niveau' if isinstance(obj, models.NiveauFormation) else 'apercu_etape')
        return format_html('<a href="{}">Prévisualiser ce contenu</a>', reverse(route, args=[obj.pk]))


class EtapeInline(admin.TabularInline):
    model = models.EtapeNiveau
    fields = ('numero', 'titre', 'type_etape', 'statut')
    readonly_fields = fields
    show_change_link = True
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(models.NiveauFormation)
class NiveauAdmin(EditorialAdmin):
    list_display = ('numero', 'titre', 'domaine', 'difficulte', 'statut', 'demonstration', 'duree_minutes', 'apercu')
    list_filter = ('domaine', 'difficulte', 'statut', 'demonstration')
    search_fields = ('titre', 'description', 'sources', 'auteur__username')
    ordering = ('numero',)
    inlines = (EtapeInline,)
    fieldsets = (
        ('Présentation du catalogue', {'fields': ('numero', 'titre', 'description', 'domaine', 'difficulte', 'duree_minutes', 'demonstration', 'seuil_reussite')}),
        ('Illustration facultative', {'fields': ('illustration', 'illustration_alt')}),
        ('Rédaction et revue', {'fields': ('sources', 'auteur', 'statut', 'approuve_par', 'soumis_le', 'approuve_le', 'publie_le', 'cree_le', 'modifie_le', 'apercu'), 'description': 'Utilisez les actions de liste pour les transitions. Toute modification remet le contenu en brouillon. Aucune approbation interne ne vaut agrément officiel.'}),
    )


class SectionInline(admin.StackedInline):
    model = models.SectionLecon
    extra = 0


# ============================================================================
# MODIFICATION DE VIRGILE — ressources directement dans la fiche d'une leçon
# L'équipe peut ajouter et ordonner plusieurs supports sans quitter la leçon.
# ============================================================================
class RessourceInline(admin.TabularInline):
    model = models.RessourcePedagogique
    extra = 1
    fields = (
        "type_ressource",
        "titre",
        "fichier",
        "url_externe",
        "description",
        "ordre",
        "actif",
    )
    ordering = ("ordre",)


class QuestionInline(admin.StackedInline):
    model = models.QuestionQuiz
    form = QuestionQuizForm
    extra = 0
    fields = ('question', 'options', 'bonne_reponse', 'explication', 'autorise_jeux', 'provenance')


@admin.register(models.EtapeNiveau)
class EtapeAdmin(EditorialAdmin):
    list_display = ("titre", "niveau", "numero", "type_etape", "statut")
    list_filter = ("statut", "type_etape", "niveau")
    ordering = ("niveau__numero", "numero")
    search_fields = ('titre', 'contenu', 'objectifs', 'sources', 'niveau__titre')
    inlines = (SectionInline, QuestionInline)
    list_select_related = ('niveau',)
    fieldsets = (
        ('Étape', {'fields': ('niveau', 'numero', 'titre', 'type_etape')}),
        ('Lecteur pédagogique', {'fields': ('objectifs', 'contenu', 'points_cles'), 'description': 'Un objectif ou point essentiel par ligne. Préférez les sections ordonnées ci-dessous. Le texte historique reste conservé.'}),
        ('Vidéo facultative', {'fields': ('video', 'video_description', 'video_transcription')}),
        ('Rédaction et revue', {'fields': ('sources', 'auteur', 'statut', 'approuve_par', 'soumis_le', 'approuve_le', 'publie_le', 'cree_le', 'modifie_le', 'apercu'), 'description': 'Une modification, même d’une section ou d’une question, exige une nouvelle revue. Approbation interne uniquement.'}),
    )

    def get_inlines(self, request, obj):
        if not obj:
            return ()
        return (QuestionInline,) if obj.type_etape == 'quiz' else (SectionInline, RessourceInline)


@admin.register(models.QuestionQuiz)
class QuestionAdmin(admin.ModelAdmin):
    form = QuestionQuizForm
    list_display = ('question', 'etape', 'autorise_jeux', 'bonne_reponse')
    list_filter = ('autorise_jeux', 'etape__statut', 'etape__niveau')
    search_fields = ('question', 'explication', 'etape__titre', 'provenance')
    autocomplete_fields = ('etape',)


class NoeudInline(admin.TabularInline):
    model=models.NoeudScenario
    extra=0
    show_change_link=True


@admin.register(models.ScenarioJeu)
class ScenarioAdmin(EditorialAdmin):
    list_display=('titre','statut','demonstration','formation','apercu')
    list_filter=('statut','demonstration')
    search_fields=('titre','description','sources')
    inlines=(NoeudInline,)


class ChoixInline(admin.StackedInline):
    model=models.ChoixScenario
    fk_name='noeud'
    extra=0
    autocomplete_fields=('suivant',)


@admin.register(models.NoeudScenario)
class NoeudAdmin(admin.ModelAdmin):
    list_display=('titre','scenario','ordre')
    list_filter=('scenario',)
    search_fields=('titre','contexte','scenario__titre')
    inlines=(ChoixInline,)


@admin.register(models.ChoixScenario)
class ChoixAdmin(admin.ModelAdmin):
    list_display=('texte','noeud','ordre','pertinent','suivant')
    list_filter=('noeud__scenario','pertinent')
    search_fields=('texte','explication','noeud__titre')
    autocomplete_fields=('noeud','suivant')


@admin.register(models.PartieJeu, models.ReponseJeu)
class ResultatsJeuxAdmin(admin.ModelAdmin):
    def get_list_display(self,request):
        return ('mode','statut','score','cree_le','apercu') if self.model is models.PartieJeu else ('partie','numero','correct','date')

    def get_list_filter(self,request):
        return ('mode','statut','apercu') if self.model is models.PartieJeu else ('correct',)

    def get_readonly_fields(self,request,obj=None):
        return [f.name for f in self.model._meta.fields]

    def has_add_permission(self,request):
        return False

    def has_change_permission(self,request,obj=None):
        return False

    def has_delete_permission(self,request,obj=None):
        return False


@admin.register(models.SectionLecon)
class SectionAdmin(admin.ModelAdmin):
    list_display = ('titre', 'etape', 'ordre')
    list_filter = ('etape__niveau',)
    search_fields = ('titre', 'texte', 'etape__titre')
    autocomplete_fields = ('etape',)


@admin.register(models.EvenementEditorial)
class JournalAdmin(admin.ModelAdmin):
    list_display = ('date', 'type_contenu', 'objet_id', 'acteur', 'avant', 'apres')
    list_filter = ('type_contenu', 'avant', 'apres')
    readonly_fields = ('date', 'type_contenu', 'objet_id', 'acteur', 'avant', 'apres', 'note')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.PublicationChallenge)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ("pseudo", "quartier", "date", "approuve")
    list_filter = ("approuve",)


# ============================================================================
# MODIFICATION DE VIRGILE — administration centralisée des ressources
# Vue autonome utile pour rechercher, corriger ou désactiver un support.
# ============================================================================
@admin.register(models.RessourcePedagogique)
class RessourcePedagogiqueAdmin(admin.ModelAdmin):
    list_display = ("titre", "type_ressource", "etape", "ordre", "actif")
    list_filter = ("type_ressource", "actif", "etape__niveau")
    search_fields = (
        "titre",
        "description",
        "etape__titre",
        "etape__niveau__titre",
    )
    autocomplete_fields = ("etape",)
    list_select_related = ("etape", "etape__niveau")
    ordering = ("etape__niveau__numero", "etape__numero", "ordre")


@admin.register(models.TraductionContenu)
class TraductionContenuAdmin(admin.ModelAdmin):
    list_display = ("content_type", "object_id", "langue", "statut", "modifie_le")
    list_filter = ("langue", "statut", "content_type")
    search_fields = ("note_revue",)
    readonly_fields = ("modifie_le",)
    ordering = ("content_type", "object_id", "langue")
    fieldsets = (
        ("Cible de la traduction", {"fields": ("content_type", "object_id", "langue")}),
        ("Contenu traduit", {"fields": ("champs",), "description": "JSON des champs traduits. Seules les traductions au statut « Validée linguistiquement » sont visibles par les utilisateurs."}),
        ("Relecture", {"fields": ("statut", "note_revue", "modifie_le")}),
    )
