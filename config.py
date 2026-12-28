# config.py — Généré/sauvegardé depuis le tableau de contrôle

import sys
from config_storage import charger_config_utilisateur, chemin_config_utilisateur


PARAMS = {   'seuil_pedale_on': 64,
    'seuil_pedale_off': 35,
    'amortissement_tenu': 0.994,
    'amortissement_sustain': 0.9985,
    'amortissement_relache': 0.91,
    'reverberation': 0.498,
    'sourdine_brightness': 0.927,
    'sourdine_vitesse': 0.5,
    'marge_x': 282,
    'ecart_trajectoires': 0.243,
    'rapport_taille_graves_aigus': 18.461,
    'brightness_min': 0.2,
    'exposant_velocite': 1.745,
    'seuil_ff': 90,
    'boost_blanc_ff': 0.55,
    'alpha_base_min': 21,
    'alpha_base_max': 87,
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
    'tempo_pulsation': 80,
    'temps_par_mesure': 4,
    'intensite_pulsation': 0.698,
    'brillance_noyau_rythmique': 0.502,
    'intensite_halo_accords': 0.498,
    'notes_reference_volume': 3.24,
    'amplification_volume_central': 2.0,
    'visibilite_portail': 0.349}


if getattr(sys, "frozen", False):
    charger_config_utilisateur(PARAMS, chemin_config_utilisateur())
