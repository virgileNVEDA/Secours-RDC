from django import forms
from .models import PublicationChallenge, QuestionQuiz


class QuestionQuizForm(forms.ModelForm):
    options = forms.CharField(widget=forms.Textarea(attrs={'rows':5}), label='Choix proposés', help_text='Un choix par ligne, dans l’ordre affiché.')
    bonne_reponse = forms.IntegerField(min_value=1, label='Numéro de la bonne réponse', help_text='1 pour le premier choix, 2 pour le deuxième, etc.')

    class Meta:
        model = QuestionQuiz
        fields = ('etape', 'question', 'options', 'bonne_reponse', 'explication', 'autorise_jeux', 'provenance')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial['options'] = '\n'.join(self.instance.options or [])
        self.initial['bonne_reponse'] = self.instance.bonne_reponse + 1

    def clean_options(self):
        options = [ligne.strip() for ligne in self.cleaned_data['options'].splitlines() if ligne.strip()]
        if len(options) < 2:
            raise forms.ValidationError('Proposez au moins deux choix.')
        return options

    def clean_bonne_reponse(self):
        return self.cleaned_data['bonne_reponse'] - 1


class ChallengeForm(forms.ModelForm):
    class Meta:
        model = PublicationChallenge
        fields = ["pseudo", "quartier", "description", "photo_avant", "photo_apres"]

    def clean(self):
        cleaned = super().clean()
        for nom in ["photo_avant", "photo_apres"]:
            image = cleaned.get(nom)
            if image and image.size > 10 * 1024 * 1024:
                self.add_error(nom, "La photo doit faire moins de 10 Mo.")
        return cleaned
