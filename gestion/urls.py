from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('connexion/', auth_views.LoginView.as_view(), name='login'),
    path('deconnexion/', auth_views.LogoutView.as_view(), name='logout'),

    path('categories/', views.categorie_liste, name='categorie_liste'),
    path('categories/nouvelle/', views.categorie_form, name='categorie_nouvelle'),
    path('categories/<int:pk>/modifier/', views.categorie_form, name='categorie_modifier'),
    path('categories/<int:pk>/supprimer/', views.categorie_supprimer, name='categorie_supprimer'),

    path('produits/', views.produit_liste, name='produit_liste'),
    path('produits/nouveau/', views.produit_form, name='produit_nouveau'),
    path('produits/<int:pk>/modifier/', views.produit_form, name='produit_modifier'),
    path('produits/<int:pk>/supprimer/', views.produit_supprimer, name='produit_supprimer'),

    path('clients/', views.client_liste, name='client_liste'),
    path('clients/nouveau/', views.client_form, name='client_nouveau'),
    path('clients/<int:pk>/modifier/', views.client_form, name='client_modifier'),
    path('clients/<int:pk>/supprimer/', views.client_supprimer, name='client_supprimer'),
    path('clients/<int:pk>/historique/', views.client_historique, name='client_historique'),

    path('fournisseurs/', views.fournisseur_liste, name='fournisseur_liste'),
    path('fournisseurs/nouveau/', views.fournisseur_form, name='fournisseur_nouveau'),
    path('fournisseurs/<int:pk>/modifier/', views.fournisseur_form, name='fournisseur_modifier'),
    path('fournisseurs/<int:pk>/supprimer/', views.fournisseur_supprimer, name='fournisseur_supprimer'),
    path('fournisseurs/<int:pk>/historique/', views.fournisseur_historique, name='fournisseur_historique'),

    path('achats/', views.achat_liste, name='achat_liste'),
    path('achats/nouveau/', views.achat_nouveau, name='achat_nouveau'),
    path('achats/<int:pk>/', views.achat_detail, name='achat_detail'),

    path('ventes/', views.vente_liste, name='vente_liste'),
    path('ventes/nouvelle/', views.vente_nouvelle, name='vente_nouvelle'),
    path('ventes/<int:pk>/', views.vente_detail, name='vente_detail'),

    path('factures/', views.facture_liste, name='facture_liste'),
    path('reglements/<str:type_doc>/<int:pk>/nouveau/', views.reglement_nouveau,
         name='reglement_nouveau'),

    path('stock/', views.stock_etat, name='stock_etat'),
    path('stock/mouvements/', views.stock_mouvements, name='stock_mouvements'),

    path('utilisateurs/', views.utilisateur_liste, name='utilisateur_liste'),
    path('utilisateurs/nouveau/', views.utilisateur_form, name='utilisateur_nouveau'),
    path('utilisateurs/<int:pk>/modifier/', views.utilisateur_form, name='utilisateur_modifier'),
    path('utilisateurs/<int:pk>/supprimer/', views.utilisateur_supprimer, name='utilisateur_supprimer'),
]
