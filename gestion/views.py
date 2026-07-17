"""Vues de l'application Gestion Commerciale."""
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDay, TruncMonth, TruncYear
from django.shortcuts import get_object_or_404, redirect, render

from . import services
from .forms import (AchatForm, CategorieForm, ClientForm, FournisseurForm,
                    LigneAchatFormSet, LigneVenteFormSet, ProduitForm,
                    ReglementForm, UtilisateurForm, VenteForm)
from .models import (Achat, Categorie, Client, Fournisseur, MouvementStock,
                     Produit, Reglement, Vente)

MONTANT = ExpressionWrapper(F('lignes__quantite') * F('lignes__prix_unitaire'),
                            output_field=DecimalField())


# ---------------------------------------------------------------- Catégories
@login_required
def categorie_liste(request):
    categories = Categorie.objects.annotate(nb_produits=Count('produits'))
    return render(request, 'categories/liste.html', {'categories': categories})


@login_required
def categorie_form(request, pk=None):
    categorie = get_object_or_404(Categorie, pk=pk) if pk else None
    form = CategorieForm(request.POST or None, instance=categorie)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Catégorie enregistrée.')
        return redirect('categorie_liste')
    return render(request, 'form.html',
                  {'form': form, 'titre': 'Catégorie', 'retour': 'categorie_liste'})


@login_required
def categorie_supprimer(request, pk):
    categorie = get_object_or_404(Categorie, pk=pk)
    if request.method == 'POST':
        try:
            categorie.delete()
            messages.success(request, 'Catégorie supprimée.')
        except Exception:
            messages.error(request, 'Suppression impossible : des produits '
                                    'sont rattachés à cette catégorie.')
        return redirect('categorie_liste')
    return render(request, 'confirm_delete.html',
                  {'objet': categorie, 'retour': 'categorie_liste'})


# ------------------------------------------------------------------ Produits
@login_required
def produit_liste(request):
    """Liste des produits avec recherche multicritères."""
    produits = Produit.objects.select_related('categorie')
    recherche = request.GET.get('q', '').strip()
    categorie_id = request.GET.get('categorie', '')
    stock_filtre = request.GET.get('stock', '')

    if recherche:
        produits = produits.filter(Q(reference__icontains=recherche) |
                                   Q(designation__icontains=recherche))
    if categorie_id:
        produits = produits.filter(categorie_id=categorie_id)
    if stock_filtre == 'rupture':
        produits = produits.filter(quantite_stock=0)
    elif stock_filtre == 'alerte':
        produits = produits.filter(quantite_stock__gt=0,
                                   quantite_stock__lte=F('seuil_alerte'))

    return render(request, 'produits/liste.html', {
        'produits': produits,
        'categories': Categorie.objects.all(),
        'recherche': recherche,
        'categorie_id': categorie_id,
        'stock_filtre': stock_filtre,
    })


@login_required
def produit_form(request, pk=None):
    produit = get_object_or_404(Produit, pk=pk) if pk else None
    form = ProduitForm(request.POST or None, instance=produit)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Produit enregistré.')
        return redirect('produit_liste')
    return render(request, 'form.html',
                  {'form': form, 'titre': 'Produit', 'retour': 'produit_liste'})


@login_required
def produit_supprimer(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == 'POST':
        try:
            produit.delete()
            messages.success(request, 'Produit supprimé.')
        except Exception:
            messages.error(request, 'Suppression impossible : ce produit '
                                    'apparaît dans des achats ou des ventes.')
        return redirect('produit_liste')
    return render(request, 'confirm_delete.html',
                  {'objet': produit, 'retour': 'produit_liste'})


# ------------------------------------------------------------------- Clients
@login_required
def client_liste(request):
    recherche = request.GET.get('q', '').strip()
    clients = Client.objects.all()
    if recherche:
        clients = clients.filter(Q(code__icontains=recherche) |
                                 Q(nom__icontains=recherche) |
                                 Q(telephone__icontains=recherche))
    return render(request, 'clients/liste.html',
                  {'clients': clients, 'recherche': recherche})


@login_required
def client_form(request, pk=None):
    client = get_object_or_404(Client, pk=pk) if pk else None
    form = ClientForm(request.POST or None, instance=client)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Client enregistré.')
        return redirect('client_liste')
    return render(request, 'form.html',
                  {'form': form, 'titre': 'Client', 'retour': 'client_liste'})


@login_required
def client_supprimer(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        try:
            client.delete()
            messages.success(request, 'Client supprimé.')
        except Exception:
            messages.error(request, 'Suppression impossible : ce client a des ventes.')
        return redirect('client_liste')
    return render(request, 'confirm_delete.html',
                  {'objet': client, 'retour': 'client_liste'})


@login_required
def client_historique(request, pk):
    """Historique des achats du client."""
    client = get_object_or_404(Client, pk=pk)
    ventes = client.ventes.prefetch_related('lignes', 'reglements')
    return render(request, 'clients/historique.html',
                  {'client': client, 'ventes': ventes})


# -------------------------------------------------------------- Fournisseurs
@login_required
def fournisseur_liste(request):
    recherche = request.GET.get('q', '').strip()
    fournisseurs = Fournisseur.objects.all()
    if recherche:
        fournisseurs = fournisseurs.filter(Q(code__icontains=recherche) |
                                           Q(nom__icontains=recherche))
    return render(request, 'fournisseurs/liste.html',
                  {'fournisseurs': fournisseurs, 'recherche': recherche})


@login_required
def fournisseur_form(request, pk=None):
    fournisseur = get_object_or_404(Fournisseur, pk=pk) if pk else None
    form = FournisseurForm(request.POST or None, instance=fournisseur)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Fournisseur enregistré.')
        return redirect('fournisseur_liste')
    return render(request, 'form.html',
                  {'form': form, 'titre': 'Fournisseur', 'retour': 'fournisseur_liste'})


@login_required
def fournisseur_supprimer(request, pk):
    fournisseur = get_object_or_404(Fournisseur, pk=pk)
    if request.method == 'POST':
        try:
            fournisseur.delete()
            messages.success(request, 'Fournisseur supprimé.')
        except Exception:
            messages.error(request, 'Suppression impossible : ce fournisseur a des achats.')
        return redirect('fournisseur_liste')
    return render(request, 'confirm_delete.html',
                  {'objet': fournisseur, 'retour': 'fournisseur_liste'})


@login_required
def fournisseur_historique(request, pk):
    """Historique des livraisons (achats) du fournisseur."""
    fournisseur = get_object_or_404(Fournisseur, pk=pk)
    achats = fournisseur.achats.prefetch_related('lignes', 'reglements')
    return render(request, 'fournisseurs/historique.html',
                  {'fournisseur': fournisseur, 'achats': achats})


# -------------------------------------------------------------------- Achats
@login_required
def achat_liste(request):
    achats = Achat.objects.select_related('fournisseur').prefetch_related(
        'lignes', 'reglements')
    return render(request, 'achats/liste.html', {'achats': achats})


@login_required
def achat_nouveau(request):
    """Créer un achat : facture générée et stock mis à jour automatiquement."""
    form = AchatForm(request.POST or None)
    formset = LigneAchatFormSet(request.POST or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            achat = form.save(commit=False)
            achat.utilisateur = request.user
            achat.save()
            formset.instance = achat
            formset.save()
            services.entrer_stock_achat(achat)
        messages.success(request, f'Achat {achat.numero} enregistré : '
                                  'facture générée et stock mis à jour.')
        return redirect('achat_detail', pk=achat.pk)
    return render(request, 'achats/form.html', {'form': form, 'formset': formset})


@login_required
def achat_detail(request, pk):
    """Facture d'achat (consultable et imprimable)."""
    achat = get_object_or_404(
        Achat.objects.select_related('fournisseur').prefetch_related(
            'lignes__produit', 'reglements'), pk=pk)
    return render(request, 'achats/detail.html', {'doc': achat, 'type_doc': 'achat'})


# -------------------------------------------------------------------- Ventes
@login_required
def vente_liste(request):
    ventes = Vente.objects.select_related('client').prefetch_related(
        'lignes', 'reglements')
    return render(request, 'ventes/liste.html', {'ventes': ventes})


@login_required
def vente_nouvelle(request):
    """Créer une vente : contrôle du stock, facture et sortie de stock auto."""
    form = VenteForm(request.POST or None)
    formset = LigneVenteFormSet(request.POST or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            vente = form.save(commit=False)
            vente.utilisateur = request.user
            vente.save()
            formset.instance = vente
            formset.save()
            services.sortir_stock_vente(vente)
        messages.success(request, f'Vente {vente.numero} enregistrée : '
                                  'facture générée et stock mis à jour.')
        return redirect('vente_detail', pk=vente.pk)
    return render(request, 'ventes/form.html', {'form': form, 'formset': formset})


@login_required
def vente_detail(request, pk):
    """Facture de vente (consultable et imprimable)."""
    vente = get_object_or_404(
        Vente.objects.select_related('client').prefetch_related(
            'lignes__produit', 'reglements'), pk=pk)
    return render(request, 'ventes/detail.html', {'doc': vente, 'type_doc': 'vente'})


# ---------------------------------------------------------------- Règlements
@login_required
def reglement_nouveau(request, type_doc, pk):
    """Enregistrer un règlement sur une facture d'achat ou de vente."""
    if type_doc == 'achat':
        document = get_object_or_404(Achat, pk=pk)
        retour = 'achat_detail'
    else:
        document = get_object_or_404(Vente, pk=pk)
        retour = 'vente_detail'

    form = ReglementForm(request.POST or None, document=document)
    if request.method == 'POST' and form.is_valid():
        reglement = form.save(commit=False)
        monnaie = Decimal('0')
        if reglement.montant > document.reste_a_payer:
            monnaie = reglement.montant - document.reste_a_payer
            reglement.montant = document.reste_a_payer
        if type_doc == 'achat':
            reglement.achat = document
        else:
            reglement.vente = document
        reglement.utilisateur = request.user
        reglement.save()
        if monnaie > 0:
            messages.info(request, f'Montant reçu supérieur au reste à payer : '
                                   f'monnaie à rendre {monnaie}.')
        if document.est_soldee:
            messages.success(request, f'Facture {document.numero} soldée.')
        else:
            messages.success(request, f'Règlement enregistré. Reste à payer : '
                                      f'{document.reste_a_payer}.')
        return redirect(retour, pk=document.pk)
    return render(request, 'reglements/form.html',
                  {'form': form, 'document': document, 'type_doc': type_doc})


@login_required
def facture_liste(request):
    """Suivi des factures soldées / non soldées."""
    statut = request.GET.get('statut', '')
    achats = list(Achat.objects.select_related('fournisseur'))
    ventes = list(Vente.objects.select_related('client'))
    factures = [{'doc': a, 'type': 'achat', 'tiers': a.fournisseur.nom} for a in achats]
    factures += [{'doc': v, 'type': 'vente', 'tiers': v.client.nom} for v in ventes]
    if statut == 'soldees':
        factures = [f for f in factures if f['doc'].est_soldee]
    elif statut == 'non_soldees':
        factures = [f for f in factures if not f['doc'].est_soldee]
    factures.sort(key=lambda f: f['doc'].date, reverse=True)
    return render(request, 'reglements/factures.html',
                  {'factures': factures, 'statut': statut})


# --------------------------------------------------------------------- Stock
@login_required
def stock_etat(request):
    produits = Produit.objects.select_related('categorie')
    valeur_totale = sum((p.valeur_stock for p in produits), Decimal('0'))
    return render(request, 'stock/etat.html',
                  {'produits': produits, 'valeur_totale': valeur_totale})


@login_required
def stock_mouvements(request):
    mouvements = MouvementStock.objects.select_related('produit')[:200]
    return render(request, 'stock/mouvements.html', {'mouvements': mouvements})


# -------------------------------------------------------------- Utilisateurs
@login_required
def utilisateur_liste(request):
    return render(request, 'utilisateurs/liste.html',
                  {'utilisateurs': User.objects.all()})


@login_required
def utilisateur_form(request, pk=None):
    utilisateur = get_object_or_404(User, pk=pk) if pk else None
    form = UtilisateurForm(request.POST or None, instance=utilisateur)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Utilisateur enregistré.')
        return redirect('utilisateur_liste')
    return render(request, 'form.html',
                  {'form': form, 'titre': 'Utilisateur', 'retour': 'utilisateur_liste'})


@login_required
def utilisateur_supprimer(request, pk):
    utilisateur = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        if utilisateur == request.user:
            messages.error(request, 'Vous ne pouvez pas supprimer votre propre compte.')
        else:
            utilisateur.delete()
            messages.success(request, 'Utilisateur supprimé.')
        return redirect('utilisateur_liste')
    return render(request, 'confirm_delete.html',
                  {'objet': utilisateur, 'retour': 'utilisateur_liste'})


# ------------------------------------------------------------ Tableau de bord
@login_required
def dashboard(request):
    """Tableau de bord décisionnel : indicateurs de performance."""
    achats = Achat.objects.all()
    ventes = Vente.objects.all()

    total_achats = sum((a.montant_ttc for a in achats), Decimal('0'))
    chiffre_affaires = sum((v.montant_ttc for v in ventes), Decimal('0'))

    creances = sum((v.reste_a_payer for v in ventes), Decimal('0'))
    dettes = sum((a.reste_a_payer for a in achats), Decimal('0'))
    encaisse = sum((r.montant for r in Reglement.objects.filter(vente__isnull=False)),
                   Decimal('0'))

    # Évolution mensuelle (HT) des ventes et des achats
    ventes_mois = (Vente.objects.annotate(mois=TruncMonth('date'))
                   .values('mois').annotate(total=Sum(MONTANT)).order_by('mois'))
    achats_mois = (Achat.objects.annotate(mois=TruncMonth('date'))
                   .values('mois').annotate(total=Sum(MONTANT)).order_by('mois'))
    ventes_jour = (Vente.objects.annotate(jour=TruncDay('date'))
                   .values('jour').annotate(total=Sum(MONTANT)).order_by('-jour')[:15])
    ventes_annee = (Vente.objects.annotate(annee=TruncYear('date'))
                    .values('annee').annotate(total=Sum(MONTANT)).order_by('annee'))

    # Meilleurs tiers
    top_fournisseurs = (Fournisseur.objects
                        .annotate(nb=Count('achats', distinct=True),
                                  total=Sum(ExpressionWrapper(
                                      F('achats__lignes__quantite') *
                                      F('achats__lignes__prix_unitaire'),
                                      output_field=DecimalField())))
                        .filter(nb__gt=0).order_by('-total')[:5])
    clients_fideles = (Client.objects.annotate(nb=Count('ventes', distinct=True))
                       .filter(nb__gt=0).order_by('-nb')[:5])
    clients_ca = (Client.objects
                  .annotate(total=Sum(ExpressionWrapper(
                      F('ventes__lignes__quantite') *
                      F('ventes__lignes__prix_unitaire'),
                      output_field=DecimalField())))
                  .filter(total__isnull=False).order_by('-total')[:5])

    # Produits
    qte_vendue = Sum('lignes_vente__quantite')
    produits_vendus = (Produit.objects.annotate(vendu=qte_vendue)
                       .filter(vendu__isnull=False))
    top_produits = produits_vendus.order_by('-vendu')[:5]
    flop_produits = produits_vendus.order_by('vendu')[:5]
    produits_rentables = (Produit.objects
                          .annotate(profit=Sum(ExpressionWrapper(
                              F('lignes_vente__quantite') *
                              (F('lignes_vente__prix_unitaire') - F('prix_achat')),
                              output_field=DecimalField())))
                          .filter(profit__isnull=False).order_by('-profit')[:5])
    produits_rupture = Produit.objects.filter(quantite_stock=0)
    produits_alerte = Produit.objects.filter(
        quantite_stock__gt=0, quantite_stock__lte=F('seuil_alerte'))

    valeur_stock = sum((p.valeur_stock for p in Produit.objects.all()), Decimal('0'))

    contexte = {
        'total_achats': total_achats, 'nb_achats': achats.count(),
        'chiffre_affaires': chiffre_affaires, 'nb_ventes': ventes.count(),
        'creances': creances, 'dettes': dettes,
        'encaisse': encaisse, 'a_encaisser': creances, 'a_payer': dettes,
        'valeur_stock': valeur_stock,
        'ventes_mois': list(ventes_mois), 'achats_mois': list(achats_mois),
        'ventes_jour': list(ventes_jour), 'ventes_annee': list(ventes_annee),
        'top_fournisseurs': top_fournisseurs,
        'clients_fideles': clients_fideles, 'clients_ca': clients_ca,
        'top_produits': top_produits, 'flop_produits': flop_produits,
        'produits_rentables': produits_rentables,
        'produits_rupture': produits_rupture, 'produits_alerte': produits_alerte,
    }
    return render(request, 'dashboard.html', contexte)
