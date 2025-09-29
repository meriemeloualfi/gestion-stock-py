from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.conf import settings

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('client', 'Client'),
        ('fournisseur', 'Fournisseur'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='client')

    def __str__(self):
        if self.first_name or self.last_name:
            name = f"{self.first_name or ''} {self.last_name or ''}".strip()
            return name if name else self.username 
        return self.username


class Client(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="client_profile", null=True) 
    nom = models.CharField(max_length=100, default='Nom inconnu') 
    prenom = models.CharField(max_length=100, default='Prénom inconnu') 
    email = models.EmailField(default='exemple@email.com') 
    tel = models.CharField(max_length=20, default='0000000000')
    adresse = models.TextField(default='Adresse inconnue')

    def __str__(self):
        return f"{self.nom} {self.prenom}"


class Fournisseur(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="fournisseur_profile",
        null=True,  
        blank=True
    )
    libelle = models.CharField(max_length=100, default="Fournisseur inconnu", verbose_name="Nom de l'entreprise")
    email = models.EmailField(default="inconnu@example.com", verbose_name="Email de contact (entreprise)")
    tel = models.CharField(max_length=20, default="0000000000", verbose_name="Téléphone (entreprise)")
    adresse = models.CharField(max_length=255, default="Adresse inconnue", verbose_name="Adresse (entreprise)")

    def __str__(self):
        if self.user:
            return f"{self.libelle} ({self.user.username})"
        return self.libelle


class Produit(models.Model):
    reference   = models.CharField(max_length=100)
    designation = models.CharField(max_length=100)
    prix        = models.DecimalField(max_digits=10, decimal_places=2)
    quantite    = models.IntegerField()
    seuil       = models.IntegerField(
        default=0,
        help_text="→ Alerte si quantité ≤ seuil"
    )
    fournisseur = models.ForeignKey(
        Fournisseur,
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    image = models.ImageField(upload_to='produits/', null=True, blank=True)

    def __str__(self):
        return self.designation

    def en_alerte(self):
        return self.quantite <= self.seuil


class Livraison(models.Model):
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.CASCADE, related_name='livraisons')
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='livraisons')
    quantite_livree = models.PositiveIntegerField(verbose_name="Quantité livrée")
    quantite = models.PositiveIntegerField(default=0)  
    date_commande = models.DateTimeField(default=timezone.now)  
    commentaire_retard = models.TextField(blank=True, default='')  
    date_livraison = models.DateTimeField(default=timezone.now, verbose_name="Date de livraison effective")
    date_livraison_prevue = models.DateTimeField(null=True, blank=True, verbose_name="Date de livraison prévue")
    
    STATUT_CHOICES = [
        ('en_attente_expedition', "En attente d'expédition"),
        ('expediee', 'Expédiée'),
        ('livree', 'Livrée'),
        ('partiellement_livree', 'Partiellement livrée'),
        ('retardee', 'Retardée'),
        ('annulee', 'Annulée'),
    ]
    statut = models.CharField(max_length=30, choices=STATUT_CHOICES, default='en_attente_expedition', verbose_name="Statut de la livraison")
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Livraison #{self.id} - {self.produit.designation} par {self.fournisseur.libelle} le {self.date_livraison.strftime('%Y-%m-%d')}"

    class Meta:
        verbose_name = "Livraison"
        verbose_name_plural = "Livraisons"
        ordering = ['-date_creation']


class ProduitPropose(models.Model):
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.CASCADE, related_name='produits_proposes')
    nom_produit_propose = models.CharField(max_length=200, verbose_name="Nom du produit proposé")
    description = models.TextField(blank=True, verbose_name="Description du produit")
    categorie_proposee = models.CharField(max_length=100, blank=True, verbose_name="Catégorie proposée")
    prix_suggere_vente = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Prix de vente suggéré aux clients")
    image_proposee = models.ImageField(upload_to='produits_proposes/', null=True, blank=True, verbose_name="Image du produit proposé")
    
    STATUT_CHOICES = [
        ('en_attente', "En attente d'approbation"),
        ('approuve', 'Approuvé'),
        ('rejete', 'Rejeté'),
        ('demande_infos', "Demande d'informations complémentaires"),
    ]
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente', verbose_name="Statut de la proposition")
    feedback_admin = models.TextField(blank=True, null=True, verbose_name="Feedback de l'administrateur")
    date_proposition = models.DateTimeField(auto_now_add=True)
    date_decision = models.DateTimeField(null=True, blank=True, verbose_name="Date de décision")

    def __str__(self):
        return f"Proposition: {self.nom_produit_propose} par {self.fournisseur.libelle}"

    class Meta:
        verbose_name = "Produit Proposé"
        verbose_name_plural = "Produits Proposés"
        ordering = ['-date_proposition']


class Stock(models.Model):
    nom = models.CharField(max_length=100, default="Stock Principal")
    emplacement = models.CharField(max_length=200, blank=True, default="Emplacement inconnu")
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nom


class MouvementStock(models.Model):
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE)
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)  
    quantite_entree = models.IntegerField(default=0)
    quantite_sortie = models.IntegerField(default=0)
    date = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.produit} @ {self.stock} le {self.date}"


class Commande(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente de confirmation'),
        ('en_cours', 'En cours de livraison'),
        ('livree', 'Livrée'),
    ]
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    quantite = models.PositiveIntegerField(default=1)
    date_commande = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')

    def __str__(self):
        return f"Commande {self.id} - {self.produit.designation} par {self.client.username}"
