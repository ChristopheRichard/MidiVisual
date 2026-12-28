import json
import os
from pathlib import Path


def chemin_config_utilisateur():
    dossier_appdata = Path(
        os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")
    )
    return dossier_appdata / "MidiVisual" / "config.json"


def charger_config_utilisateur(parametres, chemin):
    if not chemin.exists():
        return

    with chemin.open("r", encoding="utf-8") as fichier:
        parametres_enregistres = json.load(fichier)
    if not isinstance(parametres_enregistres, dict):
        raise ValueError(f"Configuration utilisateur invalide : {chemin}")

    cles_inconnues = parametres_enregistres.keys() - parametres.keys()
    if cles_inconnues:
        raise ValueError(
            "Clés de configuration inconnues : "
            + ", ".join(sorted(cles_inconnues))
        )
    parametres.update(parametres_enregistres)
