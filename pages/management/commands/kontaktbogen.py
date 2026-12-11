"""Übersicht aller Fotos der Bibliothek mit ihrer Nummer, zum Aussuchen.

    docker compose exec web python manage.py kontaktbogen

Schreibt media/kontaktbogen/bogen-1.jpg, bogen-2.jpg … (je 48 Fotos). Die
Bilder sind danach unter https://<adresse>/media/kontaktbogen/bogen-1.jpg zu
sehen. Die Nummer unter jedem Bild ist die ID für den Befehl bilder_setzen.
"""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont, ImageOps

from pages.models import LibraryPhoto

CELL, LABEL, COLUMNS, PER_SHEET = 300, 34, 8, 48


class Command(BaseCommand):
    help = "Erstellt eine Übersicht aller Fotos mit ihrer Nummer."

    def handle(self, *args, **options):
        images = []
        for photo in LibraryPhoto.objects.select_related("image").order_by("page_id", "sort_order"):
            if photo.image not in images:
                images.append(photo.image)
        if not images:
            self.stdout.write("Keine Fotos in der Bibliothek.")
            return

        folder = Path(settings.MEDIA_ROOT) / "kontaktbogen"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("bogen-*.jpg"):
            old.unlink()
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
        except OSError:
            font = ImageFont.load_default(size=22)

        for number, start in enumerate(range(0, len(images), PER_SHEET), start=1):
            chunk = images[start : start + PER_SHEET]
            rows = -(-len(chunk) // COLUMNS)
            sheet = PILImage.new("RGB", (COLUMNS * CELL, rows * (CELL + LABEL)), "white")
            draw = ImageDraw.Draw(sheet)
            for index, image in enumerate(chunk):
                x, y = (index % COLUMNS) * CELL, (index // COLUMNS) * (CELL + LABEL)
                with image.open_file() as handle:
                    thumb = PILImage.open(handle)
                    thumb = ImageOps.exif_transpose(thumb).convert("RGB")
                    thumb.thumbnail((CELL - 10, CELL - 10))
                sheet.paste(thumb, (x + (CELL - thumb.width) // 2, y + (CELL - thumb.height) // 2))
                shape = "quer" if image.width > image.height * 1.1 else "hoch" if image.height > image.width * 1.1 else "quadr."
                draw.text((x + 8, y + CELL + 4), f"#{image.pk}  {shape}  {image.width}px", fill="black", font=font)
            path = folder / f"bogen-{number}.jpg"
            sheet.save(path, quality=80)
            self.stdout.write(self.style.SUCCESS(f"{settings.MEDIA_URL}kontaktbogen/{path.name}"))
