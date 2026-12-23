import mido


class MidiFileDialogError(RuntimeError):
    pass


def choisir_fichier_midi(title):
    import tkinter
    from tkinter import filedialog

    root = None
    try:
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        return filedialog.askopenfilename(
            parent=root,
            title=title,
            filetypes=(
                ("MIDI files", "*.mid *.midi"),
                ("All files", "*.*"),
            ),
        )
    except tkinter.TclError as exc:
        raise MidiFileDialogError(str(exc)) from exc
    finally:
        if root is not None:
            root.destroy()


class MidiFilePlayer:
    def __init__(self):
        self.path = None
        self._events = []
        self._duration = 0.0
        self._index = 0
        self._started_at = None
        self._active_notes = set()

    @property
    def loaded(self):
        return self.path is not None

    @property
    def is_playing(self):
        return self._started_at is not None

    def load(self, path):
        midi_file = mido.MidiFile(path)
        events = []
        elapsed = 0.0
        for message in midi_file:
            elapsed += message.time
            if not message.is_meta:
                events.append((elapsed, message))

        self.path = path
        self._events = events
        self._duration = elapsed
        self._index = 0
        self._started_at = None
        self._active_notes.clear()

    def start(self, now):
        if not self._events:
            return False

        self._index = 0
        self._active_notes.clear()
        self._started_at = now
        return True

    def poll(self, now):
        if not self.is_playing:
            return (), False

        elapsed = now - self._started_at
        due_messages = []
        while (
            self._index < len(self._events)
            and self._events[self._index][0] <= elapsed
        ):
            message = self._events[self._index][1]
            due_messages.append(message)
            self._track_note(message)
            self._index += 1

        finished = self._index == len(self._events) and elapsed >= self._duration
        if finished:
            due_messages.extend(self._release_active_notes())
            self._started_at = None
        return tuple(due_messages), finished

    def stop(self):
        if not self.is_playing:
            return ()

        self._started_at = None
        self._index = 0
        return tuple(self._release_active_notes())

    def _track_note(self, message):
        if message.type == "note_on" and message.velocity > 0:
            self._active_notes.add((message.channel, message.note))
        elif message.type == "note_off" or (
            message.type == "note_on" and message.velocity == 0
        ):
            self._active_notes.discard((message.channel, message.note))

    def _release_active_notes(self):
        messages = [
            mido.Message("note_off", channel=channel, note=note, velocity=0)
            for channel, note in sorted(self._active_notes)
        ]
        self._active_notes.clear()
        return messages
