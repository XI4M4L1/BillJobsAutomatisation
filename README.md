# BillJobsAutomatisation

Automatisation de l'export des factures **FcV** (factures de vente) et **FcA**
(factures d'achat) depuis l'application Windows BillJobs, sans API, ODBC ni synchronisation.

## État du projet

- [x] Modèles Client / Dossier / Facture.
- [x] Classement des PDF dans Export/Client/Numéro du dossier/.
- [x] Ignorer les dossiers sans FcV/FcA et les clients sans PDF exportable.
- [x] Vérification de la signature PDF et protection contre l'écrasement.
- [x] Tests du moteur de classement.
- [x] Confirmer le parcours manuel : double-clic pour ouvrir client, dossier et facture.
- [x] Identifier le chemin d'export : Fichier > Export au format PDF.
- [x] Préparer l'activation sûre de la fenêtre BillJobs avec PyAutoGUI/PyGetWindow.
- [x] Ajouter une inspection en lecture seule de l'arbre Windows UI Automation.
- [x] Vérifier que BillJobs n'expose pas les lignes de son tableau à Windows UI Automation.\n- [x] Ajouter une première détection OCR FcA/FcV en mode lecture seule.\n- [ ] Valider la détection OCR sur l'écran réel de BillJobs.
- [ ] Calibrer l'ouverture des clients, dossiers et lignes FcV/FcA.
- [ ] Valider l'enregistrement d'une seule facture en PDF.
- [ ] Parcourir automatiquement tous les clients et dossiers.

## Installation (Windows)

Dans le dossier du dépôt :

```powershell
& $python -m pip install -r requirement.txt
```

Si la variable $python n'existe pas dans PowerShell, définissez-la avec le chemin
de votre installation Python, par exemple :

```powershell
$python = "$env:LocalAppData\Programs\Python\Python314\python.exe"
```

## Tester le classement

```powershell
& $python -m pytest -q
```

## Inspection de l'interface

Afficher les fenêtres détectées et activer une fenêtre BillJobs sans cliquer dans son contenu :

```powershell
& $python -m src.main inspect-ui --window-title "BillJobs"
```

Lire l'arbre des contrôles Windows de la fenêtre du dossier (commande sans clic ni saisie) :

```powershell
& $python -m src.main inspect-controls --window-title "22656 CAMPAGNE INSERTION"
```

Le rapport est créé dans diagnostics/billjobs_controls.txt. Il décrit les contrôles
exposés par Windows UI Automation, leurs noms, identifiants et rectangles. Si BillJobs
n'expose pas ses tableaux, nous utiliserons une autre méthode de lecture visuelle
avant d'autoriser les clics.

PyAutoGUI conserve son mécanisme d'arrêt d'urgence : placer la souris dans un coin
de l'écran interrompt les actions automatisées.

## Détection OCR (sans clic)\n\nLa commande `detect-invoices` lit l'écran avec Tesseract et affiche les lignes FcA/FcV candidates. Elle ne clique pas et ne lance aucun export.\n\nInstaller également le moteur **Tesseract OCR pour Windows** (le paquet Python pytesseract ne contient pas le moteur), puis installer les dépendances Python :\n\n```powershell\n& $python -m pip install -r requirement.txt\n```\n\nAvec le dossier BillJobs ouvert au premier plan :\n\n```powershell\n& $python -m src.main detect-invoices\n```\n\nContrôler visuellement les numéros détectés avant toute automatisation de clic.\n\n## Parcours BillJobs confirmé

1. Double-cliquer sur un client.
2. Double-cliquer sur un dossier.
3. Dans la liste directement visible du dossier, lire la colonne Pièce.
4. Ne retenir que les lignes dont le type est FcV ou FcA.
5. Double-cliquer sur chaque ligne retenue.
6. Ouvrir le menu Fichier puis choisir Export au format PDF.
7. Enregistrer le PDF dans le chemin préparé par l'automatisation.

**Important :** le numéro affiché dans le titre du dossier (ex. 13406) est le numéro
du dossier et sert au nom du répertoire. Le numéro après le type dans la colonne
Pièce (ex. FcA 12589) est le numéro de la facture et sert au nom du PDF.
Le bouton Liste pièces n'est pas nécessaire : les pièces sont déjà visibles dans
la fenêtre du dossier.

Aucun export massif ne sera lancé avant validation d'une seule facture.

## Organisation attendue

```text
Export/
└── Nom du client/
    └── 13406/
        ├── FcA_12589.pdf
        └── FcV_1541.pdf
```

Les dossiers sans FcV/FcA et les clients sans document exportable sont ignorés.
Les fichiers existants ne sont jamais écrasés et les sources ne sont jamais supprimées.
