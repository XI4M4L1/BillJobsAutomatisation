# BillJobsAutomatisation

Automatisation de l'export des factures **FcV** (factures de vente) et **FcA**
(factures d'achat) depuis l'application Windows BillJobs, sans API, ODBC ni synchronisation.

## État du projet

- [x] Modèles Client / Dossier / Facture.
- [x] Classement des PDF dans `Export/Client/Référence/`.
- [x] Ignorer les dossiers sans FcV/FcA et les clients sans PDF exportable.
- [x] Vérification de la signature PDF et protection contre l'écrasement.
- [x] Tests du moteur de classement.
- [x] Confirmer le parcours manuel : double-clic pour ouvrir client, dossier et facture.
- [x] Identifier le chemin d'export : `Fichier` > `Export au format PDF`.
- [x] Préparer l'activation sûre de la fenêtre BillJobs avec PyAutoGUI/PyGetWindow.
- [ ] Calibrer la navigation dans les listes (clients, dossiers, pièces).
- [ ] Valider l'enregistrement d'une seule facture en PDF.
- [ ] Parcourir automatiquement tous les clients et dossiers.

## Installation (Windows)

Dans le dossier du dépôt :

```powershell
& $python -m pip install -r requirement.txt
```

Si la variable `$python` n'existe pas dans PowerShell, définissez-la avec le chemin
de votre installation Python, par exemple :

```powershell
$python = "$env:LocalAppData\Programs\Python\Python314\python.exe"
```

## Tester le classement

```powershell
& $python -m pytest -q
```

## Inspecter les fenêtres Windows

BillJobs doit être ouvert. Pour afficher les fenêtres détectées et activer la fenêtre
BillJobs sans cliquer dans son contenu :

```powershell
& $python -m src.main inspect-ui --window-title "BillJobs"
```

PyAutoGUI est configuré avec son mécanisme de sécurité : déplacer la souris dans un
coin de l'écran déclenche l'arrêt d'urgence. La commande d'inspection n'effectue
aucun clic et aucun export.

## Parcours BillJobs confirmé

1. Double-cliquer sur un client.
2. Double-cliquer sur un dossier.
3. Double-cliquer sur une pièce FcV ou FcA.
4. Ouvrir le menu `Fichier`.
5. Choisir `Export au format PDF`.
6. Enregistrer le PDF dans le chemin préparé par l'automatisation.

Les coordonnées et la stratégie de parcours des listes ne sont pas encore codées :
elles doivent être calibrées à partir de l'interface réelle. Aucun export massif ne
sera lancé avant validation manuelle d'un dossier de test.

## Organisation attendue

```text
Export/
└── Nom du client/
    └── Référence du dossier/
        ├── facture-vente.pdf
        └── facture-achat.pdf
```

Les dossiers sans FcV/FcA et les clients sans document exportable sont ignorés.
Les fichiers existants ne sont jamais écrasés et les sources ne sont jamais supprimées.
