def calculer_volume_global(notes_state, notes_reference=4.0, seuil=0.01):
    energie_totale = sum(
        note["velocite"] * note["energie"]
        for note in notes_state.values()
    )
    if energie_totale <= seuil:
        return 0.0
    return max(0.0, min(1.0, energie_totale / max(1.0, notes_reference)))
