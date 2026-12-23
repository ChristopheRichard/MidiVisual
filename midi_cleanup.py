from threading import Thread


def fermer_ports_midi(inport, outport, delai=1.0):
    erreurs = []

    def fermer():
        for port in (inport, outport):
            if port is not None:
                try:
                    port.close()
                except OSError as exc:
                    erreurs.append(exc)

    thread = Thread(target=fermer, daemon=True)
    thread.start()
    thread.join(delai)
    return thread.is_alive(), tuple(erreurs)
