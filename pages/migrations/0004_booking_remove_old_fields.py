"""Alte Felder der Booking-Seite entfernen (Einleitung, Bildreihe, Überschrift Kontakt).

Die Bilder der alten Bildreihe werden mit gelöscht, samt Dateien, aber nur,
wenn sie nirgends sonst verwendet werden (Startseite, Foto-Bibliothek, About).
Die dann leere Sammlung "Booking" lässt sich im Admin unter Einstellungen ->
Sammlungen löschen.
"""

from django.db import migrations


def delete_unused_strip_images(apps, schema_editor):
    Strip = apps.get_model("pages", "BookingStripImage")
    Image = apps.get_model("core", "CustomImage")
    Rendition = apps.get_model("core", "CustomRendition")

    used_elsewhere = set()
    for app_label, model_name, field in [
        ("pages", "LibraryPhoto", "image_id"),
        ("pages", "AboutPage", "image_id"),
        ("home", "HomeTopGalleryImage", "image_id"),
        ("home", "HomeBottomGalleryImage", "image_id"),
    ]:
        model = apps.get_model(app_label, model_name)
        used_elsewhere.update(model.objects.exclude(**{field: None}).values_list(field, flat=True))

    candidates = set(Strip.objects.values_list("image_id", flat=True)) - used_elsewhere
    for image in Image.objects.filter(pk__in=candidates):
        for rendition in Rendition.objects.filter(image_id=image.pk):
            rendition.file.delete(save=False)
        image.file.delete(save=False)
        image.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("pages", "0003_photo_library"),
        ("core", "0003_custom_image"),
        ("home", "0003_home_galleries"),
    ]

    operations = [
        migrations.RunPython(delete_unused_strip_images, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="bookingpage",
            name="contact_heading",
        ),
        migrations.RemoveField(
            model_name="bookingpage",
            name="intro",
        ),
        migrations.DeleteModel(
            name="BookingStripImage",
        ),
    ]
