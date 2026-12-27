import json
import os
import sys
from pathlib import Path


# config.py — Généré/sauvegardé depuis le tableau de contrôle

PARAMS = {   'seuil_pedale_on': 64,
    'seuil_pedale_off': 35,
    'amortissement_tenu': 0.994,
    'amortissement_sustain': 0.9985,
    'amortissement_relache': 0.91,
    'reverberation': 0.578,
    'sourdine_brightness': 0.927,
    'sourdine_vitesse': 0.5,
    'marge_x': 282,
    'ecart_trajectoires': 0.243,
    'rapport_taille_graves_aigus': 20.0,
    'brightness_min': 0.2,
    'exposant_velocite': 1.6,
    'seuil_ff': 90,
    'boost_blanc_ff': 0.55,
    'alpha_base_min': 28,
    'alpha_base_max': 32,
    'port_clavier': 'MidiVisualIn 2',
    'language': 'fr',
    'port_sortie_audio': 'PianoteqIn',
    'sortie_midi_fichier': 'PianoteqIn',
    'largeur': 1408,
    'hauteur': 836,
    'fps': 60,
    'palette_active': 'Contraste max',
    'note_min': 24,
    'note_max': 96,
    'ratio_taille_min_fin': 0.45,
    'seuil_grand_cercle': 120,
    'attenuation_grand_cercle': 0.75,
    'seuil_energie_visible': 0.02,
    'tempo_pulsation': 90,
    'intensite_pulsation': 0.65,
    'notes_reference_volume': 5.0,
    'amplification_volume_central': 2.0,
    'visibilite_portail': 0.347}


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


if getattr(sys, "frozen", False):
    charger_config_utilisateur(PARAMS, chemin_config_utilisateur())
