from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.forms import inlineformset_factory, BaseInlineFormSet
from .models import (
    Moniteur,
    SessionDimanche,
    OffrandeMoniteur,
    Activite,
    TransactionActivite,
    Evenement,
    ContributionEvenement,
    MouvementCaisseGenerale,
)


# ============================================
# FORMULAIRE : MONITEUR
# ============================================
class MoniteurForm(forms.ModelForm):
    class Meta:
        model = Moniteur
        fields = ['nom', 'prenom', 'telephone', 'actif']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
        }


# ============================================
# FORMULAIRE : SESSION DIMANCHE
# ============================================
class SessionDimancheForm(forms.ModelForm):
    class Meta:
        model = SessionDimanche
        fields = [
            'date',
            'offre_premiere_classe',
            'offre_deuxieme_classe',
            'offre_troisieme_classe',
            'montant_transfere_caisse_generale',
            'note',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'offre_premiere_classe': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'offre_deuxieme_classe': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'offre_troisieme_classe': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'montant_transfere_caisse_generale': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        labels = {
            'offre_premiere_classe': 'Première Classe (FC)',
            'offre_deuxieme_classe': 'Deuxième Classe (FC)',
            'offre_troisieme_classe': 'Troisième Classe (FC)',
            'montant_transfere_caisse_generale': 'Montant à transférer dans la Caisse Générale (FC)',
        }


# ============================================
# FORMULAIRE : OFFRANDE MONITEUR (pour FormSet)
# ============================================
class OffrandeMoniteurForm(forms.ModelForm):
    class Meta:
        model = OffrandeMoniteur
        fields = ['moniteur', 'montant']
        widgets = {
            'moniteur': forms.Select(attrs={'class': 'form-control'}),
            'montant': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }


# ============================================
# FORMSET : Offrandes des Moniteurs (plusieurs moniteurs par dimanche)
# ============================================
OffrandeMoniteurFormSet = inlineformset_factory(
    SessionDimanche,
    OffrandeMoniteur,
    form=OffrandeMoniteurForm,
    extra=3,                    # Affiche 3 lignes vides par défaut
    can_delete=True,            # Permet de supprimer une ligne
    min_num=0,
    validate_min=False,
)


# ============================================
# FORMULAIRE : TRANSACTION ACTIVITÉ
# ============================================
class TransactionActiviteForm(forms.ModelForm):
    class Meta:
        model = TransactionActivite
        fields = ['activite', 'date', 'type', 'montant', 'motif']
        widgets = {
            'activite': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'type': forms.Select(attrs={'class': 'form-control'}),
            'montant': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'motif': forms.TextInput(attrs={'class': 'form-control'}),
        }


# ============================================
# FORMULAIRE : CONTRIBUTION ÉVÉNEMENT
# ============================================
class ContributionEvenementForm(forms.ModelForm):
    class Meta:
        model = ContributionEvenement
        fields = ['nom_contributeur', 'montant', 'date']
        widgets = {
            'evenement': forms.Select(attrs={'class': 'form-control'}),
            'nom_contributeur': forms.TextInput(attrs={'class': 'form-control'}),
            'montant': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }


class CustomLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Style pour le champ username
        self.fields['username'].widget.attrs.update({
            'class': 'premium-input w-full border border-slate-200 rounded-2xl pl-12 pr-4 text-slate-800 placeholder:text-slate-400 focus:outline-none',
            'placeholder': 'Votre nom d’utilisateur',
            'autocomplete': 'username'
        })

        # Style pour le champ password
        self.fields['password'].widget.attrs.update({
            'class': 'premium-input w-full border border-slate-200 rounded-2xl pl-12 pr-12 text-slate-800 placeholder:text-slate-400 focus:outline-none',
            'placeholder': 'Votre mot de passe',
            'autocomplete': 'current-password'
        })


class MouvementCaisseGeneraleForm(forms.ModelForm):
    class Meta:
        model = MouvementCaisseGenerale
        fields = ['date', 'montant', 'motif', 'source_detail']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'montant': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'motif': forms.TextInput(attrs={'class': 'form-control'}),

        }
        labels = {
            'motif': 'Motif de la sortie',
        }