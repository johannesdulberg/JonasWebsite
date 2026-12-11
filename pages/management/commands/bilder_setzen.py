"""Setzt ausgewählte Fotos (per Nummer aus dem Kontaktbogen) auf Startseite und Other.

    docker compose exec web python manage.py bilder_setzen \\
        --titelbild 12 --foto 34 --video 56 --social 78 --about 90 \\
        --kontakt 11 --prints 22

Jede Angabe ist optional. Was fehlt, bleibt, wie es ist.
"""

from django.core.management.base import BaseCommand, CommandError
from wagtail.images import get_image_model
from wagtail.models import Site

from home.models import HomePage
from pages.models import OtherPage

TILES = {"foto": "Foto", "video": "Video", "social": "Social", "about": "About"}


class Command(BaseCommand):
    help = "Setzt ausgewählte Fotos auf Startseite und Other."

    def add_arguments(self, parser):
        for name in ["titelbild", *TILES, "kontakt", "prints"]:
            parser.add_argument(f"--{name}", type=int, metavar="NR")

    def handle(self, *args, **options):
        Image = get_image_model()

        def image(name):
            if options[name] is None:
                return None
            try:
                return Image.objects.get(pk=options[name])
            except Image.DoesNotExist:
                raise CommandError(f"Kein Bild mit der Nummer {options[name]} (--{name}).")

        site = Site.objects.get(is_default_site=True)
        home = HomePage.objects.get(pk=site.root_page.pk)
        for field, name in [("hero_image", "titelbild"), ("contact_image", "kontakt"), ("print_image", "prints")]:
            if (img := image(name)) is not None:
                setattr(home, field, img)
        tiles = list(home.tiles.all())
        for tile in tiles:
            for name, title in TILES.items():
                if tile.title.lower() == title.lower() and (img := image(name)) is not None:
                    tile.image = img
        home.tiles = tiles
        home.save_revision(log_action=True).publish()

        other = OtherPage.objects.child_of(site.root_page).first()
        if other is not None:
            for field, name in [("video_poster", "video"), ("social_poster", "social"), ("prints_image", "prints")]:
                if (img := image(name)) is not None:
                    setattr(other, field, img)
            other.save_revision(log_action=True).publish()
        self.stdout.write(self.style.SUCCESS("Bilder gesetzt."))
