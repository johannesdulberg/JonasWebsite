import tempfile
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings
from PIL import Image as PillowImage

BEFORE = [("pages", "0003_photo_library"), ("home", "0003_home_galleries"), ("core", "0005_set_booking_page")]
AFTER = [("pages", "0004_booking_remove_old_fields")]


def png():
    buffer = BytesIO()
    PillowImage.new("RGB", (4, 4), (200, 10, 10)).save(buffer, "PNG")
    return ContentFile(buffer.getvalue())


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class RemoveBookingStripTests(TransactionTestCase):
    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    def test_only_unused_strip_images_are_deleted(self):
        apps = self.migrate(BEFORE)
        Image = apps.get_model("core", "CustomImage")
        Collection = apps.get_model("wagtailcore", "Collection")
        Page = apps.get_model("wagtailcore", "Page")
        BookingPage = apps.get_model("pages", "BookingPage")
        AboutPage = apps.get_model("pages", "AboutPage")
        Strip = apps.get_model("pages", "BookingStripImage")
        ContentType = apps.get_model("contenttypes", "ContentType")

        root = Collection.objects.first()

        def image(name):
            img = Image(title=name, collection=root, width=4, height=4)
            img.file = default_storage.save(f"original_images/{name}.png", png())
            img.save()
            return img

        only_booking, shared = image("only_booking"), image("shared")
        only_file = only_booking.file.name
        storage = default_storage

        parent = Page.objects.get(depth=1)
        def child(model, title, slug, path, **extra):
            ct, _ = ContentType.objects.get_or_create(app_label="pages", model=model.__name__.lower())
            return model.objects.create(title=title, slug=slug, path=path, depth=2, numchild=0,
                                        url_path=f"/{slug}/", content_type=ct, locale_id=parent.locale_id,
                                        **extra)
        booking = child(BookingPage, "Booking", "booking-x", parent.path + "9001")
        child(AboutPage, "About", "about-x", parent.path + "9002", image=shared)
        Strip.objects.create(page=booking, image=only_booking, sort_order=0)
        Strip.objects.create(page=booking, image=shared, sort_order=1)

        apps = self.migrate(AFTER)
        Image = apps.get_model("core", "CustomImage")
        self.assertFalse(Image.objects.filter(title="only_booking").exists())
        self.assertTrue(Image.objects.filter(title="shared").exists())
        self.assertFalse(storage.exists(only_file))
