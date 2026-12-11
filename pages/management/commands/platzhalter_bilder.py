"""Setzt die Bilder aus pages/platzhalter/ auf Startseite und Other.

    docker compose exec web python manage.py platzhalter_bilder
    docker compose exec web python manage.py platzhalter_bilder --ersetzen

Ohne --ersetzen werden nur leere Felder gefüllt. Mit --ersetzen werden auch
schon gesetzte Bilder ausgetauscht (z. B. das Titelbild aus der alten Galerie).
Die Bilder landen in der Sammlung "Startseite". Ein Bild wird nur einmal
hochgeladen; wird eine Datei ausgetauscht, kommt sie als neues Bild dazu. Es sind echte Fotos von Jonas.
"""

import hashlib
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from wagtail.images import get_image_model
from wagtail.models import Collection, Site

from home.models import HomePage
from pages.models import OtherPage

FOLDER = Path(__file__).resolve().parents[2] / "platzhalter"

# Datei -> (Titel, Fokus als Mittelpunkt x, y und Breite, Höhe in Pixeln oder None)
IMAGES = {
    "titelbild": ("Startseite: Titelbild", (1020, 700, 240, 260)),
    "kachel-foto": ("Startseite: Kachel Foto", (1020, 600, 700, 900)),
    "kachel-video": ("Startseite: Kachel Video", (1170, 850, 360, 500)),
    "kachel-social": ("Startseite: Kachel Social", (990, 840, 840, 1200)),
    "kachel-about": ("Startseite: Kachel About", (700, 800, 900, 1100)),
    "balken-kontakt": ("Startseite: Kontakt-Balken", None),
    "balken-prints": ("Startseite: Print-Balken", None),
}

# Kachel-Titel -> Datei
TILES = {"Foto": "kachel-foto", "Video": "kachel-video", "Social": "kachel-social", "About": "kachel-about"}


class Command(BaseCommand):
    help = "Setzt die Bilder aus pages/platzhalter/ auf Startseite und Other."

    def add_arguments(self, parser):
        parser.add_argument("--ersetzen", action="store_true", help="Auch schon gesetzte Bilder austauschen.")

    def handle(self, *args, ersetzen=False, **options):
        self.replace = ersetzen
        site = Site.objects.get(is_default_site=True)
        images = self.upload()

        home = HomePage.objects.get(pk=site.root_page.pk)
        changed = self.assign(home, "hero_image", images["titelbild"])
        changed |= self.assign(home, "contact_image", images["balken-kontakt"])
        changed |= self.assign(home, "print_image", images["balken-prints"])
        tiles = list(home.tiles.all())
        for tile in tiles:
            name = TILES.get(tile.title.capitalize())
            if name:
                changed |= self.assign(tile, "image", images[name])
        if changed:
            home.tiles = tiles
            home.save_revision(log_action=True).publish()
            self.stdout.write(self.style.SUCCESS("Startseite aktualisiert."))

        other = OtherPage.objects.child_of(site.root_page).first()
        if other is not None:
            changed = self.assign(other, "video_poster", images["kachel-video"])
            changed |= self.assign(other, "social_poster", images["kachel-social"])
            changed |= self.assign(other, "prints_image", images["balken-prints"])
            if changed:
                other.save_revision(log_action=True).publish()
                self.stdout.write(self.style.SUCCESS("Other aktualisiert."))

    def assign(self, obj, field, image):
        current = getattr(obj, f"{field}_id")
        if current == image.pk or (current is not None and not self.replace):
            return False
        setattr(obj, field, image)
        return True

    def upload(self):
        Image = get_image_model()
        root = Collection.get_first_root_node()
        collection = root.get_children().filter(name="Startseite").first()
        if collection is None:
            collection = root.add_child(name="Startseite")

        images = {}
        for name, (title, focus) in IMAGES.items():
            path = FOLDER / f"{name}.jpg"
            file_hash = hashlib.sha1(path.read_bytes()).hexdigest()
            image = Image.objects.filter(file_hash=file_hash, collection=collection).first()
            if image is None:
                with open(path, "rb") as handle:
                    image = Image(
                        title=title, collection=collection, file=File(handle, name=f"{name}.jpg"), file_hash=file_hash,
                    )
                    if focus:
                        image.focal_point_x, image.focal_point_y, image.focal_point_width, image.focal_point_height = focus
                    image.save()
                self.stdout.write(f"Hochgeladen: {title}")
            images[name] = image
        return images
