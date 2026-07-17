"""Formulaires de l'application."""
from django import forms
from django.contrib.auth.models import User
from django.forms import inlineformset_factory

from .models import (Achat, Categorie, Client, Fournisseur, LigneAchat,
                     LigneVente, Produit, Reglement, Vente)


def _bootstrap(form):
    """Applique les classes Bootstrap aux champs."""
    for champ in form.fields.values():
        widget = champ.widget
        if isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs.setdefault('class', 'form-select')
        elif isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault('class', 'form-check-input')
        else:
            widget.attrs.setdefault('class', 'form-control')


class BaseForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap(self)


class CategorieForm(BaseForm):
    class Meta:
        model = Categorie
        fields = ['nom', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class ProduitForm(BaseForm):
    class Meta:
        model = Produit
        fields = ['reference', 'designation', 'categorie',
                  'prix_achat', 'prix_vente', 'seuil_alerte']
        # quantite_stock volontairement exclu : le stock est géré
        # automatiquement par les achats et les ventes.


class ClientForm(BaseForm):
    class Meta:
        model = Client
        fields = ['code', 'nom', 'telephone', 'email', 'adresse']


class FournisseurForm(BaseForm):
    class Meta:
        model = Fournisseur
        fields = ['code', 'nom', 'telephone', 'email', 'adresse']


class ChampDate(forms.DateTimeField):
    def __init__(self, **kwargs):
        super().__init__(
            label='Date', required=True,
            input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M', '%d/%m/%Y'],
            widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            **kwargs)


class AchatForm(BaseForm):
    date = ChampDate()

    class Meta:
        model = Achat
        fields = ['fournisseur', 'date', 'taux_tva']


class VenteForm(BaseForm):
    date = ChampDate()

    class Meta:
        model = Vente
        fields = ['client', 'date', 'taux_tva']


class LigneAchatForm(BaseForm):
    class Meta:
        model = LigneAchat
        fields = ['produit', 'quantite', 'prix_unitaire']


class LigneVenteForm(BaseForm):
    class Meta:
        model = LigneVente
        fields = ['produit', 'quantite', 'prix_unitaire']

    def clean(self):
        data = super().clean()
        produit = data.get('produit')
        quantite = data.get('quantite')
        if produit and quantite and quantite > produit.quantite_stock:
            raise forms.ValidationError(
                f'Stock insuffisant pour « {produit.designation} » : '
                f'{produit.quantite_stock} disponible(s), {quantite} demandé(s).'
            )
        return data


LigneAchatFormSet = inlineformset_factory(
    Achat, LigneAchat, form=LigneAchatForm, extra=1, min_num=1,
    validate_min=True, can_delete=False)

LigneVenteFormSet = inlineformset_factory(
    Vente, LigneVente, form=LigneVenteForm, extra=1, min_num=1,
    validate_min=True, can_delete=False)


class ReglementForm(BaseForm):
    class Meta:
        model = Reglement
        fields = ['montant', 'mode_paiement']

    def __init__(self, *args, document=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.document = document

    def clean_montant(self):
        montant = self.cleaned_data['montant']
        if montant <= 0:
            raise forms.ValidationError('Le montant doit être positif.')
        # Un montant supérieur au reste à payer est accepté :
        # il sera plafonné et la monnaie à rendre affichée (voir la vue).
        return montant


class UtilisateurForm(forms.ModelForm):
    """Création / modification d'un utilisateur de l'application."""
    mot_de_passe = forms.CharField(
        label='Mot de passe', required=False,
        widget=forms.PasswordInput,
        help_text='Laisser vide pour ne pas modifier.')

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'is_staff', 'is_active']
        labels = {
            'username': "Nom d'utilisateur", 'first_name': 'Prénom',
            'last_name': 'Nom', 'is_staff': 'Administrateur', 'is_active': 'Actif',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _bootstrap(self)
        if not self.instance.pk:
            self.fields['mot_de_passe'].required = True
            self.fields['mot_de_passe'].help_text = ''

    def save(self, commit=True):
        user = super().save(commit=False)
        mdp = self.cleaned_data.get('mot_de_passe')
        if mdp:
            user.set_password(mdp)
        if commit:
            user.save()
        return user
