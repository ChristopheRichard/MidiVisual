# MidiVisual

[Français](#français) | [English](#english)

## Français

MidiVisual transforme les événements MIDI en visualisation animée. Chaque note devient une bulle colorée rendue par des shaders OpenGL : sa couleur suit la palette choisie, sa taille dépend de la hauteur de la note et son intensité de la vélocité. Le volume global estime la puissance des notes à partir de leur vélocité et de leur énergie, puis la convertit en amplitude visuelle; les notes graves y contribuent davantage que les notes aiguës. Le curseur « Rapport taille graves/aigus » règle l'écart de taille entre les notes graves et aiguës. Le curseur « Temps par mesure » (de 1 à 8) répartit les attaques autour du cercle selon leur instant dans la mesure : à 4 temps, chaque battement correspond à un quart de tour, et des doubles croches successives apparaissent à intervalles réguliers. Chaque attaque laisse aussi un petit marqueur indépendant pendant une mesure, même si plusieurs attaques concernent la même hauteur. Le curseur « Brillance du noyau rythmique » règle la luminosité de ces marqueurs de 0 (invisibles) à 1 (brillance actuelle). Le curseur « Halo des accords » règle le halo additif de 0 (désactivé) à 1 (un peu plus intense qu'actuellement). Le tempo calculé ou manuel fixe la vitesse du lanceur de notes. Le curseur « Réverbération » prolonge l'extinction des notes après le note-off et la fin du sustain; les notes graves gardent leur énergie plus longtemps que les aiguës. Les notes jaillissent du centre et progressent vers l'extérieur dans un tunnel; leurs couleurs translucides se mêlent. Le portail central pulse à chaque temps, et sa taille ainsi que l'éclat du tunnel suivent le volume global. Les notes s'éteignent au note-off (ou avec la pédale sustain) et le rendu revient au noir lorsque l'énergie est retombée. L'intensité de la pulsation et le tempo, qui règle aussi la vitesse du tunnel, se modifient dans le panneau de calibrage [Tab]; l'amplification du cercle central reste réglable dans `config.py`.

Les curseurs affichent une valeur normalisée de 0 à 1 (sauf le tempo en BPM et le nombre de temps par mesure); l’application la convertit vers la plage réelle de chaque réglage.

L’application reçoit les notes d’un clavier MIDI ou lit un fichier MIDI pour tester le rendu sans jouer. La lecture d’un fichier est visuelle par défaut ; elle peut aussi être envoyée à Pianoteq.

### Prérequis

- Windows
- Python 3.12 recommandé
- Un pilote graphique compatible OpenGL
- Un port MIDI d’entrée disponible au démarrage (clavier physique ou port virtuel loopMIDI)
- Pianoteq et loopMIDI uniquement si tu souhaites entendre le son dans Pianoteq

Si aucun port MIDI d’entrée n’est disponible au démarrage, MidiVisual affiche maintenant un message explicatif. Sans clavier, démarre loopMIDI et crée un port virtuel avant de lancer le logiciel.

Pour projeter uniquement l’animation, choisis **Affichage > Plein écran**. Les menus, réglages et pointeur sont masqués ; une indication temporaire rappelle le raccourci **Échap**, qui revient à la fenêtre sans fermer l’application.

### Installation

Depuis PowerShell, à la racine du projet :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Pour lancer l’application :

```powershell
python main.py
```

Si l’environnement virtuel n’est pas activé :

```powershell
.\.venv\Scripts\python.exe main.py
```

### Créer le port PianoteqIn avec loopMIDI

loopMIDI crée des ports MIDI virtuels pour relier des applications sous Windows. Les ports restent disponibles tant que loopMIDI fonctionne.

1. Télécharge et installe loopMIDI depuis le [site officiel de loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html).
2. Lance loopMIDI et crée un port nommé exactement **PianoteqIn** avec le bouton **+**.
3. Laisse loopMIDI ouvert ou minimisé dans la zone de notification.
4. Dans les réglages MIDI de Pianoteq, active **PianoteqIn** comme entrée MIDI.
5. Dans MidiVisual, choisis **Paramètres > Sortie MIDI > PianoteqIn** pour envoyer à Pianoteq les notes des fichiers MIDI importés.

La sortie des fichiers MIDI est réglée sur **Aucune** par défaut. Le réglage **PianoteqIn** ne concerne que les fichiers importés ; le relais du clavier physique reste inchangé. Appuie sur **S** ou utilise le bouton de sauvegarde pour conserver les réglages.

### Tester la visualisation avec un fichier MIDI

1. Lance loopMIDI et vérifie qu’au moins un port MIDI d’entrée existe.
2. Démarre MidiVisual avec `python main.py`.
3. Si nécessaire, sélectionne le port d’entrée dans **Paramètres > Clavier MIDI**.
4. Choisis **Fichier > Importer fichier MIDI**, puis sélectionne un fichier `.mid` ou `.midi`.
5. Clique sur **Lecture** pour lancer la visualisation et sur **Stop** pour l’arrêter.

MidiVisual exige un port d’entrée même si tu ne joues pas au clavier. Sans clavier physique, crée un second port loopMIDI, par exemple **MidiVisualIn**, puis sélectionne-le comme clavier dans MidiVisual. Garde **PianoteqIn** comme port de sortie ; évite d’utiliser le même port pour l’entrée et la sortie de MidiVisual afin de prévenir une boucle MIDI.

Pour entendre le fichier importé, vérifie que Pianoteq reçoit **PianoteqIn**, puis sélectionne **Paramètres > Sortie MIDI > PianoteqIn** dans MidiVisual. Le fichier est lu une fois ; clique de nouveau sur **Lecture** pour le rejouer.

### Lancer les tests

Depuis la racine du projet :

```powershell
python -m unittest discover -s tests -v
```

Les tests vérifient notamment le minutage MIDI, les commandes Lecture/Stop et les menus. Ils ne lancent pas la fenêtre graphique OpenGL.

### Créer le dossier Windows pour Inno Setup

Depuis PowerShell, à la racine du projet :

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean MidiVisual.spec
```

Le script `midivisual.iss` utilise le dossier `dist\MidiVisual`. Compile-le avec Inno Setup Compiler ; l’installeur est généré dans `setup-output\MidiVisual-Setup-1.2.exe`. Dans la version installée, les réglages sauvegardés seront conservés dans `%APPDATA%\MidiVisual\config.json`.

## English

MidiVisual turns MIDI events into an animated visualisation. Each note appears as a coloured bubble rendered with OpenGL shaders. Its colour follows the selected palette, its size depends on pitch, and its intensity depends on velocity. Overall volume estimates note power from velocity and energy, then converts it to visual amplitude; lower notes contribute more than higher notes. The “Bass/treble size ratio” slider adjusts the size difference between low and high notes. “Beats per measure” (1 to 8) places note attacks around the circle according to their position in the measure: at 4 beats, each beat spans a quarter turn, so successive sixteenth notes appear at regular intervals. Each attack also leaves an independent small marker for one measure, including repeated attacks at the same pitch. “Rhythmic core brightness” adjusts these markers from 0 (invisible) to 1 (current brightness). “Chord halo” controls the additive halo from 0 (off) to 1 (slightly stronger than its current level). The calculated or manual tempo controls the speed of the note launcher. The “Reverberation” slider extends note release after note-off and sustain ends; lower notes retain their energy longer than higher notes. Notes emerge from the centre and travel outward through a tunnel, blending their translucent colours. The central portal pulses on every beat, while its size and the tunnel's glow respond to overall volume. Notes fade after note-off (or while sustain is active), and the image returns to black once their energy has faded. Pulse intensity and tempo (which also controls tunnel speed) can be adjusted in the calibration panel [Tab]; central-circle amplification remains configurable in `config.py`.

Sliders display normalized values from 0 to 1 (except tempo in BPM and beats per measure); the application maps them to each setting's actual range.

The application can receive notes from a MIDI keyboard or play a MIDI file to test the visuals without performing. File playback is visual-only by default; it can also be sent to Pianoteq.

### Requirements

- Windows
- Python 3.12 recommended
- A graphics driver that supports OpenGL
- At least one MIDI input port available at startup (a physical keyboard or a loopMIDI virtual port)
- Pianoteq and loopMIDI are only required if you want to hear audio in Pianoteq

If no MIDI input port is available at startup, MidiVisual now displays an explanatory message. Without a keyboard, start loopMIDI and create a virtual port before launching the application.

To project only the animation, choose **View > Full screen**. Menus, settings, and the mouse pointer are hidden; a temporary hint shows that **Esc** returns to the window without closing the application.

### Installation

In PowerShell, from the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the application:

```powershell
python main.py
```

If the virtual environment is not activated:

```powershell
.\.venv\Scripts\python.exe main.py
```

### Create the PianoteqIn port with loopMIDI

loopMIDI creates virtual MIDI ports that connect applications on Windows. The ports are available while loopMIDI is running.

1. Download and install loopMIDI from the [official loopMIDI website](https://www.tobias-erichsen.de/software/loopmidi.html).
2. Start loopMIDI and create a port named exactly **PianoteqIn** using the **+** button.
3. Keep loopMIDI running or minimised in the system tray.
4. In Pianoteq's MIDI settings, enable **PianoteqIn** as a MIDI input.
5. In MidiVisual, choose **Settings > MIDI output > PianoteqIn** to send imported MIDI-file events to Pianoteq.

MIDI-file output defaults to **None**. The **PianoteqIn** setting applies only to imported files; physical-keyboard routing is unchanged. Press **S** or use the Save button to keep your settings.

### Test the visuals with a MIDI file

1. Start loopMIDI and make sure at least one MIDI input port is available.
2. Start MidiVisual with `python main.py`.
3. If needed, select the input port under **Settings > MIDI keyboard**.
4. Choose **File > Import MIDI file**, then select a `.mid` or `.midi` file.
5. Click **Play** to start the visualisation and **Stop** to stop it.

MidiVisual requires a MIDI input port even when you are not playing a keyboard. Without a physical keyboard, create a second loopMIDI port, such as **MidiVisualIn**, and select it as the keyboard input in MidiVisual. Keep **PianoteqIn** as the output port; avoid using the same port for both MidiVisual input and output to prevent a MIDI feedback loop.

To hear the imported file, make sure Pianoteq receives **PianoteqIn**, then select **Settings > MIDI output > PianoteqIn** in MidiVisual. Files play once; click **Play** again to replay.

### Run the tests

From the project root:

```powershell
python -m unittest discover -s tests -v
```

The tests cover MIDI event timing, Play/Stop controls, and menu interactions. They do not open the OpenGL application window.

### Build the Windows folder for Inno Setup

From PowerShell at the project root:

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean MidiVisual.spec
```

The `midivisual.iss` script uses the `dist\MidiVisual` folder. Compile it with Inno Setup Compiler; the installer is generated at `setup-output\MidiVisual-Setup-1.2.exe`. In the installed version, saved settings are stored in `%APPDATA%\MidiVisual\config.json`.
