"""Logique métier : gestion automatique du stock.

Le stock n'est JAMAIS modifié manuellement : seules les fonctions
ci-dessous, appelées lors de la validation d'un achat ou d'une vente,
mettent à jour les quantités et tracent les mouvements.
"""
from django.db import transaction

from .models import MouvementStock


@transaction.atomic
def entrer_stock_achat(achat):
    """Entrée en stock suite à un achat validé."""
    for ligne in achat.lignes.select_related('produit'):
        produit = ligne.produit
        produit.quantite_stock += ligne.quantite
        produit.save(update_fields=['quantite_stock'])
        MouvementStock.objects.create(
            produit=produit,
            type_mouvement='ENTREE',
            quantite=ligne.quantite,
            document=achat.numero,
            stock_apres=produit.quantite_stock,
        )


@transaction.atomic
def sortir_stock_vente(vente):
    """Sortie de stock suite à une vente validée."""
    for ligne in vente.lignes.select_related('produit'):
        produit = ligne.produit
        produit.quantite_stock -= ligne.quantite
        produit.save(update_fields=['quantite_stock'])
        MouvementStock.objects.create(
            produit=produit,
            type_mouvement='SORTIE',
            quantite=ligne.quantite,
            document=vente.numero,
            stock_apres=produit.quantite_stock,
        )
