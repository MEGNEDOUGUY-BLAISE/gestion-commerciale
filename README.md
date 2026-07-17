# TP — Application de Gestion Commerciale (Django)

Application web de gestion commerciale (inspirée de Sage Saari) : clients,
fournisseurs, catégories, produits, achats, ventes, factures, règlements,
stock automatique et tableau de bord décisionnel.

## Installation

```bash
# 1. Installer les dépendances (dans un terminal, à la racine du projet)
pip install -r requirements.txt

# 2. Créer la base de données
python manage.py migrate

# 3. Créer le premier utilisateur (administrateur)
python manage.py createsuperuser

# 4. Lancer le serveur
python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000/ et se connecter.

## Fonctionnalités

- **Produits** : CRUD complet + recherche multicritères (référence,
  désignation, catégorie, état du stock). Champs : référence, désignation,
  catégorie, prix d'achat, prix de vente, quantité en stock, seuil d'alerte.
- **Clients / Fournisseurs** : CRUD + historique d'achats / de livraisons.
- **Achats** : associés à un fournisseur, plusieurs lignes d'articles,
  facture d'achat générée automatiquement, entrée en stock automatique.
- **Ventes** : associées à un client, plusieurs articles, facture de vente
  automatique, sortie de stock automatique avec contrôle de disponibilité.
- **Factures** : numérotation automatique (FA-xxxxx / FV-xxxxx), calcul
  HT / TVA / TTC, impression (bouton Imprimer → PDF via le navigateur),
  suivi soldées / non soldées.
- **Règlements** : paiement en une ou plusieurs échéances, date, montant,
  mode de paiement, solde restant. Une facture est soldée uniquement quand
  le montant TTC est entièrement réglé.
- **Stock** : jamais modifié manuellement — uniquement par les achats
  (entrées) et les ventes (sorties). Historique complet des mouvements.
- **Tableau de bord** : CA, total achats, évolutions journalière/mensuelle/
  annuelle (graphique Chart.js), meilleurs clients et fournisseurs, produits
  les plus/moins vendus et les plus rentables, ruptures et alertes de stock,
  créances, dettes, encaissements.
- **Utilisateurs** : gestion des comptes de l'application (+ admin Django
  sur /admin/).

## Structure du projet

```
gestion_commerciale/
├── manage.py
├── gestion_commerciale/     # configuration du projet (settings, urls)
├── gestion/                 # application principale
│   ├── models.py            # entités (produits, tiers, documents, stock...)
│   ├── forms.py             # formulaires + validation (stock, règlements)
│   ├── services.py          # logique métier : mouvements de stock
│   ├── views.py             # vues (CRUD, achats/ventes, dashboard)
│   └── urls.py              # routes
└── templates/               # interface (Bootstrap 5)
```

La TVA par défaut est de 19,25 % (modifiable dans `settings.py` ou
facture par facture).
