import math

RAYON_AIGU_REFERENCE = 10
AMORTISSEMENT_RELACHE_REVERB_AIGU = 0.992
AMORTISSEMENT_RELACHE_REVERB_GRAVE = 0.997
EXPOSANT_VELOCITE_VOLUME = 3.5


def calculer_volume_global(
    notes_state,
    notes_reference=4.0,
    seuil=0.01,
    note_min=24,
    note_max=96,
):
    plage_notes = max(1, note_max - note_min)
    energie_brute = 0.0
    energie_ponderee = 0.0
    for note, data in notes_state.items():
        if data["energie"] == 0.0:
            continue
        energie_note = data["velocite"] * data["energie"]
        ratio_grave = max(0.0, min(1.0, (note_max - note) / plage_notes))
        energie_brute += energie_note
        puissance_note = (
            data["velocite"] ** EXPOSANT_VELOCITE_VOLUME
            * data["energie"] ** 2
        )
        energie_ponderee += puissance_note * (1.0 + ratio_grave)

    if energie_brute <= seuil:
        return 0.0
    puissance_normalisee = max(
        0.0,
        min(1.0, energie_ponderee / max(1.0, notes_reference)),
    )
    return math.sqrt(puissance_normalisee)


def creer_note_redeclenchee(note, note_data):
    if note_data["energie"] <= 0.0:
        return None
    animation = note_data.copy()
    animation["note"] = note
    return animation


def reactiver_note_redeclenchee(note_data, donnees_relachement, delai, delai_max):
    if not 0.0 <= delai <= delai_max:
        return False
    note_data["active"] = True
    note_data["sustain"] = False
    note_data["energie"] = donnees_relachement["energie"]
    return True


def calculer_energie_apres_temps(energie, amortissement_par_image, delta_time, fps):
    nombre_images = max(0.0, delta_time) * max(0.0, fps)
    if nombre_images == 0.0:
        return energie
    return energie * amortissement_par_image ** nombre_images


def calculer_amortissement_relache(
    amortissement_base,
    reverberation,
    note,
    note_min,
    note_max,
):
    intensite = max(0.0, min(1.0, reverberation))
    plage_notes = max(1, note_max - note_min)
    ratio_grave = max(0.0, min(1.0, (note_max - note) / plage_notes))
    amortissement_reverberation = (
        AMORTISSEMENT_RELACHE_REVERB_AIGU
        + ratio_grave
        * (
            AMORTISSEMENT_RELACHE_REVERB_GRAVE
            - AMORTISSEMENT_RELACHE_REVERB_AIGU
        )
    )
    return amortissement_base + intensite * (
        amortissement_reverberation - amortissement_base
    )


def calculer_facteur_croissance(progression, duree=0.18):
    facteur_initial = 0.48
    facteur_final = 1.0
    progression = max(0.0, progression)
    duree = max(0.001, duree)
    return facteur_initial + (facteur_final - facteur_initial) * (
        1.0 - math.exp(-4.0 * progression / duree)
    )


def calculer_position_orbitale(
    note,
    progression,
    note_min,
    note_max,
    largeur,
    hauteur,
    rayon_initial,
    vitesse_sortie,
    marge_x=0.0,
    ecart_trajectoires=1.0,
    phase_mesure=None,
):
    plage_notes = max(1, note_max - note_min + 1)
    ratio_note = max(0.0, min(1.0, (note - note_min) / plage_notes))
    if phase_mesure is None:
        ecart_trajectoires = max(0.0, min(1.5, ecart_trajectoires))
        angle = -math.pi / 2.0 + ratio_note * 2.0 * math.pi * ecart_trajectoires
    else:
        angle = -math.pi / 2.0 + (phase_mesure % 1.0) * 2.0 * math.pi
    rayon = rayon_initial + max(0.0, progression) * vitesse_sortie
    largeur_tunnel = max(0.0, largeur - 2.0 * max(0.0, marge_x))
    echelle_largeur = largeur_tunnel / max(1.0, min(largeur, hauteur))
    centre_x = largeur / 2.0
    centre_y = hauteur / 2.0
    return (
        centre_x + math.cos(angle) * rayon * echelle_largeur,
        centre_y + math.sin(angle) * rayon,
    )


def calculer_rayon_octave(note, note_min, note_max, rapport_taille):
    plage_notes = max(1, note_max - note_min)
    ratio_grave = max(0.0, min(1.0, (note_max - note) / plage_notes))
    rapport_taille = max(1.0, rapport_taille)
    return RAYON_AIGU_REFERENCE * rapport_taille**ratio_grave
