"""Setzt die KI-Platzhalterbilder (pages/platzhalter/) auf Startseite und Other.

    docker compose exec web python manage.py platzhalter_bilder
    docker compose exec web python manage.py platzhalter_bilder --ersetzen

Ohne --ersetzen werden nur leere Felder gefüllt. Mit --ersetzen werden auch
schon gesetzte Bilder ausgetauscht (z. B. das Titelbild aus der alten Galerie).
Die Bilder landen in der Sammlung "KI-Platzhalter" und werden nur einmal
hochgeladen. Die Prompts dazu stehen in KI-BILDER.md.
"""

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
    "titelbild-wanderer": ("KI: Wanderer im Nebel", None),
    "kachel-foto": ("KI: Kamera im Regen", (620, 640, 700, 700)),
    "kachel-video": ("KI: Kinokamera auf Gimbal", (650, 520, 700, 800)),
    "kachel-social": ("KI: Handy filmt Mountainbiker", (640, 560, 1000, 800)),
    "kachel-about": ("KI: Fotograf am Bulli", (560, 620, 700, 800)),
    "balken-kontakt": ("KI: Schreibtisch mit Kamera", None),
    "balken-prints": ("KI: Gerahmte Prints", None),
}

# Kachel-Titel -> Datei
TILES = {"Foto": "kachel-foto", "Video": "kachel-video", "Social": "kachel-social", "About": "kachel-about"}


class Command(BaseCommand):
    help = "Setzt die KI-Platzhalterbilder auf Startseite und Other."

    def add_arguments(self, parser):
        parser.add_argument("--ersetzen", action="store_true", help="Auch schon gesetzte Bilder austauschen.")

    def handle(self, *args, ersetzen=False, **options):
        self.replace = ersetzen
        site = Site.objects.get(is_default_site=True)
        images = self.upload()

        home = HomePage.objects.get(pk=site.root_page.pk)
        changed = self.assign(home, "hero_image", images["titelbild-wanderer"])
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
        collection = root.get_children().filter(name="KI-Platzhalter").first()
        if collection is None:
            collection = root.add_child(name="KI-Platzhalter")

        images = {}
        for name, (title, focus) in IMAGES.items():
            image = Image.objects.filter(title=title, collection=collection).first()
            if image is None:
                with open(FOLDER / f"{name}.jpg", "rb") as handle:
                    image = Image(title=title, collection=collection, file=File(handle, name=f"{name}.jpg"))
                    if focus:
                        image.focal_point_x, image.focal_point_y, image.focal_point_width, image.focal_point_height = focus
                    image.save()
                self.stdout.write(f"Hochgeladen: {title}")
            images[name] = image
        return images
