from django.contrib import admin
from .models import (
    CustomUser, Client, Fournisseur, Produit, Stock, Commande,
    Livraison, ProduitPropose
)
from django.contrib.auth.admin import UserAdmin
from django.utils import timezone

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('role',)}),
    )

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Client)
admin.site.register(Produit)
admin.site.register(Stock)

@admin.register(Fournisseur)
class FournisseurAdmin(admin.ModelAdmin):
    list_display = ('libelle', 'user', 'email', 'tel')
    search_fields = ('libelle', 'user__username', 'email')
    raw_id_fields = ('user',)

@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ('client', 'produit', 'quantite', 'statut', 'date_commande')
    list_filter = ('statut', 'date_commande')
    search_fields = ('client__username', 'produit__designation')

@admin.register(Livraison)
class LivraisonAdmin(admin.ModelAdmin):
    list_display = ('id', 'fournisseur', 'produit', 'quantite_livree', 'date_livraison', 'statut')
    list_filter = ('statut', 'date_livraison', 'fournisseur', 'produit')
    search_fields = ('fournisseur__libelle', 'produit__designation', 'id')
    date_hierarchy = 'date_livraison'

@admin.register(ProduitPropose)
class ProduitProposeAdmin(admin.ModelAdmin):
    list_display = ('nom_produit_propose', 'fournisseur', 'statut', 'date_proposition')
    list_filter = ('statut', 'date_proposition', 'fournisseur')
    search_fields = ('nom_produit_propose', 'fournisseur__libelle')
    list_editable = ('statut',)
    actions = ['mark_as_approuve', 'mark_as_rejete']

    def mark_as_approuve(self, request, queryset):
        queryset.update(statut='approuve', date_decision=timezone.now())
    mark_as_approuve.short_description = "Marquer les propositions sélectionnées comme Approuvées"

    def mark_as_rejete(self, request, queryset):
        queryset.update(statut='rejete', date_decision=timezone.now())
    mark_as_rejete.short_description = "Marquer les propositions sélectionnées comme Rejetées"

    def get_actions(self, request):
        actions = super().get_actions(request)
        return actions
