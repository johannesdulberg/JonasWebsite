# TODO

## Beschlossen, noch nicht umgesetzt

- [ ] **Terminbuchung anschließen.** Freie Zeiten kommen jetzt vom Server
  (`pages/booking.py`, `/api/booking-slots/`): Arbeitszeiten (Mo–Fr, 9–12 und
  13–17 Uhr, 30 Minuten, 6 Wochen) minus belegte Termine aus dem Google-Kalender
  (`BOOKING_ICS_URL` in der .env, nur lesend, an den Browser gehen nur freie
  Uhrzeiten). Offen: Arbeitszeiten im Admin pflegen, Buchung speichern (und
  den gebuchten Termin sofort als belegt behandeln), Bestätigung per E-Mail an
  beide Seiten, Spam-Schutz.
- [ ] **Umzug von DigitalOcean zu netcup (VPS Lite 1).** Grund: DigitalOcean
  sperrt ausgehend auch Port 587, damit gehen keine Mails über das eigene
  Postfach; netcup ist günstiger und in Deutschland. Schritte: bei netcup
  nachfragen, ob ausgehend Port 587 offen ist; VPS Lite 1 mit Ubuntu 24.04 und
  SSH-Key bestellen; einrichten wie in DEPLOY.md (Docker, Firewall, Repo,
  .env mit neuer IP in SITE_ADDRESS, DJANGO_ALLOWED_HOSTS usw., BOOKING_ICS_URL
  übernehmen); Inhalte mit export-data.sh/import-data.sh übertragen (vom Mac,
  solange auf dem DO-Server nichts im Admin geändert wurde, sonst vom
  DO-Server); Port 587 auf dem neuen Server testen; danach beide
  DigitalOcean-Droplets löschen.
- [ ] **Mailversand einrichten** (für Buchungsbestätigungen und das
  Nachrichten-Formular). Bevorzugt über das vorhandene Postfach des Bruders
  (SMTP, Port 587), ohne zusätzlichen Dienst; geht erst nach dem Umzug zu
  netcup (DigitalOcean sperrt die Mail-Ports). Fallback: Versanddienst mit
  HTTP-API (z. B. Brevo, kostenlos aber mit "Sent with Brevo"-Fußzeile). Schritte: klären, wo die DNS-Einstellungen von
  jonasduelberg.com verwaltet werden (Wix-Konto → Domains, oder anderer
  Anbieter); Brevo-Konto anlegen, Absender-Domain verifizieren (SPF/DKIM-
  Einträge beim DNS eintragen, ändert nichts an der Wix-Seite); API-Key in die
  .env. Bis dahin schreibt die Seite Mails nur ins Log.
- [ ] **Entscheidungen für die Buchung:** Absender- und Empfängeradresse
  (z. B. termine@jonasduelberg.com, Mail der Assistentin); dürfen Kunden per
  Link absagen; Vorlaufzeit (bisher 1 Stunde) und Zeitraum (bisher 6 Wochen).
- [ ] **Feiertage nicht buchbar machen:** gesetzliche Feiertage NRW
  automatisch, dazu Heiligabend und Silvester.
- [ ] **Kalender der Assistentin eintragen:** Zum Testen steht Johannes'
  eigener Kalender in BOOKING_ICS_URL. Für den echten Betrieb die geheime
  iCal-Adresse ihres Kalenders in die .env auf dem Server.
- [ ] **Nachrichten-Formular anschließen.** Name, E-Mail, Nachricht; zeigt
  beim Absenden nur einen Hinweis. Offen: speichern und per E-Mail zustellen,
  Spam-Schutz ohne Fremddienst, Einwilligungs-Hinweis zum Datenschutz.
- [ ] **Texte der Kontaktseite im Admin pflegbar machen.** Überschrift,
  Untertitel usw. stehen vorerst im Template. Die Art des Termins (Videocall,
  Telefonat, vor Ort) wird gewählt, geht aber noch nirgends hin; vor Ort hat
  vorerst keinen Umkreis. (Die alten Felder Einleitung, Bildreihe und Überschrift Kontakt sind
  entfernt, 08.12.2026; die leere Sammlung "Booking" im Admin löschen.)
- [ ] **Showreels für Video und Social** (gibt es noch nicht) auf der Seite
  Other hochladen. Die alten Seiten /video/ und /social/ sind offline und
  leiten auf die Abschnitte weiter; löschen, wenn alles passt.
- [ ] **Cinemagramme auf der Seite Other eintragen.** Die Videos liegen noch
  unter Dokumente (Other bearbeiten -> Cinemagramme).
- [ ] **KI-Bilder durch echte ersetzen** (Startseite, Other). Prompts in
  KI-BILDER.md. Die Foto-Seite bleibt bei echten Fotos.
- [ ] **Shop-Adresse eintragen**, sobald North & Berg läuft (Einstellungen ->
  Kopf- und Fußzeile -> Shop). Dann zeigen Startseite und Other den Link. Das
  Shop-Konzept (Stripe + Lexware) gilt jetzt für North & Berg.
- [ ] **Alte Galerien der Startseite entfernen.** Sie stehen nicht mehr auf der
  Seite (das erste Bild wurde Titelbild), die Daten sind noch da.
- [ ] **About-Seite ausbauen:** Wer, Team, Fakten, Arbeitsweise, Kameras,
  Links zu Instagram/TikTok/YouTube und zum Shop, Kundenlogos.
- [ ] **Text über der Fußzeile prüfen** ("Lust auf ein Shooting? Kurzes
  Telefonat …" passt nicht mehr ganz, Einstellungen -> Kontakt-Aufruf).
- [ ] **Reihenfolge der Fotos in der Bibliothek über Bewertungen.** Jedes Foto
  bekommt im Admin eine Bewertung (z. B. 1 bis 5 Sterne); die Bibliothek zeigt
  die besten zuerst. Idee dazu: Die Bewertung bestimmt auch die Größe in der
  Collage, die besten Fotos landen in den großen Feldern. Bisher gilt die
  Reihenfolge, in der die Fotos auf der Seite "Foto" stehen (per Ziehen
  sortierbar).
- [ ] **Design festlegen.** Menü und Foto-Bibliothek haben vorerst das jetzige
  Aussehen; Entwürfe A–D liegen vor.

## Vorschläge (nicht umgesetzt, brauchen eine Entscheidung)

Dinge, die mir beim Bauen aufgefallen sind. Nichts davon ist gemacht.

1. **Datenschutzerklärung und Impressum anpassen (vor dem Livegang nötig).**
   Der Text ist 1:1 von der Wix-Seite übernommen und beschreibt deren Technik:
   Wix als Baukasten und Hoster, Wix-Cookies, Google Analytics, eingebettete
   Social-Media-Elemente. Auf die neue Seite trifft das nicht zu, dafür fehlen
   der neue Hoster und die Server-Logs. Im Impressum steht außerdem noch
   "§ 5 TMG" (heute § 5 DDG).
2. **Bildbeschreibungen (Alt-Texte).** Alle importierten Bilder haben eine leere
   Beschreibung. Für Suchmaschinen und Screenreader wären kurze Beschreibungen
   sinnvoll; gepflegt werden sie im Admin am Bild.
3. **Bildunterschrift in der Großansicht.** Wix zeigt dort den Dateinamen
   (z. B. DSC01890.jpg). Hier erscheint die Beschreibung des Bildes, solange
   sie leer ist also nichts.
4. **Sprechende Bildtitel.** Die Bilder heißen in der Bibliothek
   "Commercial 07" usw. Das erleichtert das Wiederfinden wenig.
5. **Vorschaubild für die Cinemagramme**, sobald sie wieder eingebunden sind.
6. **Galerien der Startseite automatisch weiterlaufen lassen**, falls sie das
   bei Wix tun (konnte ich nicht sehen).
7. **Suchmaschinen und Teilen:** Beschreibungstext pro Seite, Vorschaubild für
   geteilte Links, sitemap.xml und robots.txt.
8. **Favicon** (das kleine Symbol im Browser-Tab) fehlt.
9. **Fehlerseiten** (404 "nicht gefunden", 500) haben noch das Aussehen der
   Wagtail-Vorlage.
10. **Suche** unter /search/ stammt aus der Wagtail-Vorlage, ist ungestaltet
    und nirgends verlinkt: entfernen oder gestalten.
11. **AVIF zusätzlich zu WebP** für noch kleinere Bilddateien.
12. **Weiterleitungen von den alten Adressen.** /commercial/, /outdoor/ und
    /other/ gibt es nicht mehr. Weiterleitungen auf /foto/?tag=commercial usw.
    erhalten Google-Rankings und alte Links. Wagtail hat dafür eine Funktion
    im Admin (Einstellungen → Weiterleitungen).
13. **Collage beschneidet manche Fotos stark**, wenn es mehr Hochformate als
    hohe Felder gibt. Abhilfe: Fokuspunkte setzen oder eine zweite
    Baustein-Form für hochformatlastige Auswahl.

## Erledigt

- [x] **Social-Media-Icons in der Fußzeile** statt der Textlinks (09.10.2026).
