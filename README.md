# BillJobsAutomatisation

Automatisation de l'export des factures **FcV** (factures de vente) et **FcA**
(factures d'achat) depuis l'application Windows BillJobs, sans API ni ODBC.

## État du projet

- [x] Modèles Client / Dossier / Facture.
- [x] Classement des PDF dans `Export/Client/Référence/`.
- [x] Ignorer les dossiers sans FcV/FcA et les clients sans PDF exportable.
- [x] Vérification de la signature PDF et protection contre l'écrasement.
- [x] Tests du moteur de classement.
- [ ] Adapter la navigation à l'interface BillJobs réellement installée.
- [ ] Tester l'export d'une facture en conditions réelles.
- [ ] Parcourir automatiquement tous les clients et dossiers.

## Installation (Windows)

Dans le dossier du dépôt :

```powershell
py -3 -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirement.txt
```

## Tester le classement

```powershell
python -m pytest -q
```

Créer un fichier `manifest.json` :

```json
{
  "clients": [
    {
      "name": "Client A",
      "dossiers": [
        {
          "reference": "14807",
          "invoices": [
            {"type": "FcV", "pdf": "C:/Temp/FcV_14807.pdf"},
            {"type": "FcA", "pdf": "C:/Temp/FcA_14807.pdf"}
          ]
        }
      ]
    }
  ]
}
```

Puis lancer :

```powershell
python -m src.main organize manifest.json --output Export
```

Les chemins PDF du manifeste doivent pointer vers des PDF déjà exportés. Le programme
ne crée aucun dossier client/dossier s'il n'a aucun PDF valide à y placer. Il ne
supprime jamais les sources et ne remplace jamais un fichier existant.

## Préparer l'adaptateur BillJobs

Sur le poste Windows où BillJobs est ouvert, récupérer le titre exact de sa fenêtre
puis lancer :

```powershell
python -m src.main inspect-ui --window-title "TITRE DE LA FENETRE"
```

La commande affiche les contrôles accessibles via Windows UI Automation. Ces
informations permettront de configurer les sélecteurs de navigation et d'export.
Ne pas lancer d'export massif avant validation sur un dossier de test.

## Limite importante

La navigation exacte de BillJobs ne peut pas être finalisée à distance sans connaître
les contrôles et boîtes de dialogue de la version installée. Le moteur de classement
est préparé, mais le parcours automatique complet reste à valider sur le poste Windows.
