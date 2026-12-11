# KI-Bilder (Platzhalter)

Vorläufige Bilder für alle Stellen außer der Foto-Seite. Sie werden ersetzt,
sobald echte Fotos da sind. Prompts auf Englisch, weil die Generatoren damit
zuverlässiger arbeiten.

Richtung: hell, warm, einladend, Werbefotografie. Goldene Stunde oder klares
Tageslicht, echte Menschen in Aktion, kräftige aber natürliche Farben. Kein
Nebel-Grusel, keine dunklen Räume. Gemeinsamer Stil, an jeden Prompt anhängen:

> Style: bright commercial advertising photography, golden hour sunlight or
> clear daylight, warm and inviting, vibrant natural colors, crisp detail,
> high dynamic range, lifestyle campaign look, shot on full-frame camera,
> photorealistic, no text, no logos, no watermark

Hochladen: Admin -> Bilder, dann Fokuspunkt setzen (wichtig für die
quadratischen Kacheln). Oder die Dateien in `pages/platzhalter/` mit gleichem
Namen ersetzen und `python manage.py platzhalter_bilder --ersetzen` laufen
lassen (vorher die alten Bilder der Sammlung "KI-Platzhalter" löschen).

## Startseite

| Stelle | Datei | Format | Prompt |
| --- | --- | --- | --- |
| Titelbild | titelbild | 16:9, mind. 2400 px breit | A hiker in a red rain jacket standing on a rocky summit at golden hour, warm sun low on the horizon, rolling green hills and a lake far below, wide open sky, person in the right third, lots of calm space on the left for a headline, epic wide campaign shot |
| Kachel FOTO | kachel-foto | 1:1 | A photographer kneeling in a sunlit alpine meadow shooting a mountain bike rider against the evening sun, warm backlight, lens flare, focus on camera and hands |
| Kachel VIDEO | kachel-video | 1:1 | A small film crew on a sunny hillside, cinema camera on a gimbal following a trail runner, warm light, behind-the-scenes of an outdoor brand commercial |
| Kachel SOCIAL | kachel-social | 1:1 | A smiling young woman filming a vertical video of a friend jumping into a clear mountain lake on a bright summer day, phone in focus, joyful mood |
| Kachel ABOUT | kachel-about | 1:1 | A friendly photographer in his late twenties leaning against an old VW camper van on a sunny meadow, camera in hand, relaxed smile, warm afternoon light |
| Kontakt-Balken | balken-kontakt | 21:9 | A bright, airy studio desk by a large window, laptop with photo editing open, coffee, camera, plants, morning sunlight, clean and friendly, empty space on the left |
| Print-Balken | balken-prints | 21:9 | Three large framed landscape prints on a light gallery wall, sunny golden-hour mountain and lake motifs, bright daylight, Scandinavian interior, empty space on the left |

## Seite Other

Video und Social nutzen vorerst die Bilder der Kacheln, Prints das Bild des
Print-Balkens. Eigene Standbilder bei Bedarf:

| Stelle | Format | Prompt |
| --- | --- | --- |
| Video: Standbild | 16:9 | A cyclist sprinting along a sunny coastal road, shot from a moving car with a cinema camera rig visible in the foreground, warm afternoon light |
| Social: Standbild | 9:16 | Vertical shot of a smiling climber reaching the top of a sunlit rock face, blue sky, energetic and bright |

## Bewusst ohne KI

- **Foto-Seite**: nur echte Fotos (auch das Titelbild oben).
- **About-Porträt**: besser ein echtes Foto von Jonas. Ein KI-Gesicht auf der
  Vorstellungsseite wirkt schnell unehrlich.
- **Cinemagramme**: sind ohnehin echte Videos.
