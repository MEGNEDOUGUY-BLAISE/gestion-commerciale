from django.contrib import admin

from .models import (Achat, Categorie, Client, Fournisseur, LigneAchat,
                     LigneVente, MouvementStock, Produit, Reglement, Vente)


class LigneAchatInline(admin.TabularInline):
    model = LigneAchat
    extra = 0


class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0


@admin.register(Achat)
class AchatAdmin(admin.ModelAdmin):
    list_display = ['numero', 'fournisseur', 'date']
    inlines = [LigneAchatInline]


@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = ['numero', 'client', 'date']
    inlines = [LigneVenteInline]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ['reference', 'designation', 'categorie',
                    'prix_achat', 'prix_vente', 'quantite_stock']
    search_fields = ['reference', 'designation']
    list_filter = ['categorie']


admin.site.register([Categorie, Client, Fournisseur, Reglement, MouvementStock])
admin.site.site_header = 'Gestion Commerciale - Administration'
