from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, Client, Fournisseur, Produit, Livraison, ProduitPropose

class ClientRegisterForm(UserCreationForm):
    nom = forms.CharField(max_length=100)
    prenom = forms.CharField(max_length=100)
    email = forms.EmailField()
    tel = forms.CharField(max_length=20)
    adresse = forms.CharField(widget=forms.Textarea)

    class Meta:
        model = CustomUser
        fields = ['username', 'password1', 'password2']

class FournisseurProfileForm(forms.ModelForm):
    class Meta:
        model = Fournisseur
        fields = ['libelle', 'email', 'tel', 'adresse']
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 3}),
        }

class LivraisonForm(forms.ModelForm):
    date_livraison_prevue = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    # Optional: date_livraison if the fournisseur sets it directly
    # date_livraison = forms.DateField(
    #     widget=forms.DateInput(attrs={'type': 'date'}),
    #     required=False
    # )

    class Meta:
        model = Livraison
        fields = ['produit', 'quantite_livree', 'date_livraison_prevue', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Optionally, filter the queryset for products, e.g., only active products
        # self.fields['produit'].queryset = Produit.objects.filter(actif=True)
        self.fields['produit'].queryset = Produit.objects.all() # For now, all products

class ProduitProposeForm(forms.ModelForm):
    class Meta:
        model = ProduitPropose
        fields = [
            'nom_produit_propose',
            'description',
            'categorie_proposee',
            'prix_suggere_vente',
            'image_proposee'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # You might want to provide choices for categorie_proposee if it's a CharField
        # with predefined choices, or link it to a Categorie model.
        # For now, it's a simple CharField.
        pass
