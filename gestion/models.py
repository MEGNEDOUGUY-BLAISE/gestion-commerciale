"""Modèles de l'application Gestion Commerciale.

Entités : Catégorie, Produit, Client, Fournisseur, Achat, LigneAchat,
Vente, LigneVente, Règlement, MouvementStock.
"""
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Categorie(models.Model):
    """Catégorie de produits."""
    nom = models.CharField('Nom', max_length=100, unique=True)
    description = models.TextField('Description', blank=True)

    class Meta:
        verbose_name = 'Catégorie'
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Produit(models.Model):
    """Produit géré en stock."""
    reference = models.CharField('Référence', max_length=30, unique=True)
    designation = models.CharField('Désignation', max_length=200)
    categorie = models.ForeignKey(Categorie, verbose_name='Catégorie',
                                  on_delete=models.PROTECT, related_name='produits')
    prix_achat = models.DecimalField("Prix d'achat", max_digits=12, decimal_places=2)
    prix_vente = models.DecimalField('Prix de vente', max_digits=12, decimal_places=2)
    quantite_stock = models.PositiveIntegerField('Quantité en stock', default=0)
    seuil_alerte = models.PositiveIntegerField("Seuil d'alerte", default=5)

    class Meta:
        verbose_name = 'Produit'
        ordering = ['designation']

    def __str__(self):
        return f'{self.reference} - {self.designation}'

    @property
    def en_rupture(self):
        return self.quantite_stock == 0

    @property
    def sous_seuil(self):
        return 0 < self.quantite_stock <= self.seuil_alerte

    @property
    def valeur_stock(self):
        return self.quantite_stock * self.prix_achat

    @property
    def marge_unitaire(self):
        return self.prix_vente - self.prix_achat


class Client(models.Model):
    code = models.CharField('Code', max_length=20, unique=True)
    nom = models.CharField('Nom / Raison sociale', max_length=150)
    telephone = models.CharField('Téléphone', max_length=30, blank=True)
    email = models.EmailField('Email', blank=True)
    adresse = models.CharField('Adresse', max_length=255, blank=True)

    class Meta:
        verbose_name = 'Client'
        ordering = ['nom']

    def __str__(self):
        return f'{self.code} - {self.nom}'

    @property
    def total_achats(self):
        """Chiffre d'affaires TTC réalisé avec ce client."""
        return sum((v.montant_ttc for v in self.ventes.all()), Decimal('0'))

    @property
    def creance(self):
        """Montant restant dû par le client."""
        return sum((v.reste_a_payer for v in self.ventes.all()), Decimal('0'))


class Fournisseur(models.Model):
    code = models.CharField('Code', max_length=20, unique=True)
    nom = models.CharField('Nom / Raison sociale', max_length=150)
    telephone = models.CharField('Téléphone', max_length=30, blank=True)
    email = models.EmailField('Email', blank=True)
    adresse = models.CharField('Adresse', max_length=255, blank=True)

    class Meta:
        verbose_name = 'Fournisseur'
        ordering = ['nom']

    def __str__(self):
        return f'{self.code} - {self.nom}'

    @property
    def total_achats(self):
        return sum((a.montant_ttc for a in self.achats.all()), Decimal('0'))

    @property
    def dette(self):
        """Montant restant à payer au fournisseur."""
        return sum((a.reste_a_payer for a in self.achats.all()), Decimal('0'))


class DocumentCommercial(models.Model):
    """Classe abstraite commune aux achats et aux ventes (facture)."""
    numero = models.CharField('Numéro', max_length=20, unique=True, blank=True)
    date = models.DateTimeField('Date', default=timezone.now)
    taux_tva = models.DecimalField('Taux TVA (%)', max_digits=5, decimal_places=2,
                                   default=Decimal(settings.TAUX_TVA))
    utilisateur = models.ForeignKey(User, verbose_name='Utilisateur', null=True,
                                    on_delete=models.SET_NULL, related_name='+')

    class Meta:
        abstract = True
        ordering = ['-date']

    PREFIXE = 'DOC'

    def save(self, *args, **kwargs):
        if not self.numero:
            dernier = type(self).objects.order_by('-id').first()
            suivant = (dernier.id + 1) if dernier else 1
            self.numero = f'{self.PREFIXE}-{suivant:05d}'
        super().save(*args, **kwargs)

    @property
    def montant_ht(self):
        return sum((l.montant for l in self.lignes.all()), Decimal('0'))

    @property
    def montant_tva(self):
        return (self.montant_ht * self.taux_tva / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def montant_ttc(self):
        return self.montant_ht + self.montant_tva

    @property
    def montant_paye(self):
        return sum((r.montant for r in self.reglements.all()), Decimal('0'))

    @property
    def reste_a_payer(self):
        return self.montant_ttc - self.montant_paye

    @property
    def est_soldee(self):
        """La facture est soldée quand tout le montant TTC est réglé."""
        return self.reste_a_payer <= 0


class Achat(DocumentCommercial):
    """Achat auprès d'un fournisseur (génère une facture d'achat)."""
    PREFIXE = 'FA'
    fournisseur = models.ForeignKey(Fournisseur, verbose_name='Fournisseur',
                                    on_delete=models.PROTECT, related_name='achats')

    class Meta(DocumentCommercial.Meta):
        verbose_name = 'Achat'

    def __str__(self):
        return f'{self.numero} ({self.fournisseur.nom})'


class Vente(DocumentCommercial):
    """Vente à un client (génère une facture de vente)."""
    PREFIXE = 'FV'
    client = models.ForeignKey(Client, verbose_name='Client',
                               on_delete=models.PROTECT, related_name='ventes')

    class Meta(DocumentCommercial.Meta):
        verbose_name = 'Vente'

    def __str__(self):
        return f'{self.numero} ({self.client.nom})'


class LigneAchat(models.Model):
    achat = models.ForeignKey(Achat, on_delete=models.CASCADE, related_name='lignes')
    produit = models.ForeignKey(Produit, verbose_name='Produit',
                                on_delete=models.PROTECT, related_name='lignes_achat')
    quantite = models.PositiveIntegerField('Quantité', default=1)
    prix_unitaire = models.DecimalField('Prix unitaire HT', max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Ligne d'achat"

    def __str__(self):
        return f'{self.produit.designation} x {self.quantite}'

    @property
    def montant(self):
        return self.quantite * self.prix_unitaire


class LigneVente(models.Model):
    vente = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name='lignes')
    produit = models.ForeignKey(Produit, verbose_name='Produit',
                                on_delete=models.PROTECT, related_name='lignes_vente')
    quantite = models.PositiveIntegerField('Quantité', default=1)
    prix_unitaire = models.DecimalField('Prix unitaire HT', max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = 'Ligne de vente'

    def __str__(self):
        return f'{self.produit.designation} x {self.quantite}'

    @property
    def montant(self):
        return self.quantite * self.prix_unitaire


class Reglement(models.Model):
    """Règlement (paiement partiel ou total) d'une facture d'achat ou de vente."""
    MODES = [
        ('ESPECES', 'Espèces'),
        ('CHEQUE', 'Chèque'),
        ('VIREMENT', 'Virement bancaire'),
        ('MOBILE', 'Mobile Money'),
        ('CARTE', 'Carte bancaire'),
    ]
    achat = models.ForeignKey(Achat, null=True, blank=True,
                              on_delete=models.CASCADE, related_name='reglements')
    vente = models.ForeignKey(Vente, null=True, blank=True,
                              on_delete=models.CASCADE, related_name='reglements')
    date = models.DateTimeField('Date du paiement', auto_now_add=True)
    montant = models.DecimalField('Montant versé', max_digits=12, decimal_places=2)
    mode_paiement = models.CharField('Mode de paiement', max_length=10,
                                     choices=MODES, default='ESPECES')
    utilisateur = models.ForeignKey(User, null=True, on_delete=models.SET_NULL,
                                    related_name='reglements')

    class Meta:
        verbose_name = 'Règlement'
        ordering = ['-date']

    def __str__(self):
        doc = self.achat or self.vente
        return f'Règlement {self.montant} sur {doc.numero if doc else "?"}'

    @property
    def document(self):
        return self.achat or self.vente

    @property
    def solde_restant(self):
        """Solde restant sur la facture après ce règlement."""
        return self.document.reste_a_payer if self.document else Decimal('0')


class MouvementStock(models.Model):
    """Mouvement de stock : généré UNIQUEMENT par les achats (entrée)
    et les ventes (sortie). Le stock n'est jamais modifié manuellement."""
    TYPES = [('ENTREE', 'Entrée (achat)'), ('SORTIE', 'Sortie (vente)')]

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE,
                                related_name='mouvements')
    type_mouvement = models.CharField('Type', max_length=10, choices=TYPES)
    quantite = models.PositiveIntegerField('Quantité')
    date = models.DateTimeField('Date', auto_now_add=True)
    document = models.CharField('Document', max_length=30, blank=True,
                                help_text='Numéro de la facture à l’origine du mouvement')
    stock_apres = models.PositiveIntegerField('Stock après mouvement')

    class Meta:
        verbose_name = 'Mouvement de stock'
        ordering = ['-date']

    def __str__(self):
        signe = '+' if self.type_mouvement == 'ENTREE' else '-'
        return f'{self.produit.reference} {signe}{self.quantite} ({self.document})'
