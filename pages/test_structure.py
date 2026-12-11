"""Umbau auf HOME / FOTO / OTHER / ABOUT / CONTACT und die neuen Seiten."""

from django.core.management import call_command
from django.test import TestCase
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Page, Site

from core.models import SiteSettings
from home.models import HomePage
from pages.models import BookingPage, OtherPage, StandardPage
from pages.setup import ensure_pages


class RestructureTests(TestCase):
    def setUp(self):
        self.site = Site.objects.get(is_default_site=True)
        home = self.site.root_page
        # Stand vor dem Umbau.
        for title in ["Video", "Social"]:
            home.add_child(instance=StandardPage(title=title, slug=title.lower(), show_in_menus=True, body="<p>x</p>"))
        self.booking = home.add_child(instance=BookingPage(title="Booking", slug="booking", show_in_menus=True))
        settings = SiteSettings.for_site(self.site)
        settings.booking_page = Page.objects.get(pk=self.booking.pk)
        settings.save()

    def test_old_pages_become_new_structure(self):
        call_command("update_structure", stdout=open("/dev/null", "w"))
        home = Page.objects.get(pk=self.site.root_page.pk)
        self.assertEqual(
            [page.slug for page in home.get_children().live().in_menu()],
            ["foto", "other", "about", "contact"],
        )
        contact = BookingPage.objects.get(pk=self.booking.pk)
        self.assertEqual((contact.slug, contact.title, contact.url_path), ("contact", "Contact", "/home/contact/"))
        self.assertEqual(SiteSettings.for_site(self.site).booking_page_id, contact.pk)

        # Video und Social bleiben erhalten, sind aber offline.
        video = StandardPage.objects.get(slug="video")
        self.assertFalse(video.live)
        self.assertEqual(video.body, "<p>x</p>")

        # Alte Adressen leiten weiter.
        response = self.client.get("/booking/")
        self.assertEqual(response.status_code, 301)
        self.assertTrue(response["Location"].endswith("/contact/"))
        self.assertRedirects(self.client.get("/video/"), "/other/#video", status_code=301, fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/social/"), "/other/#social", status_code=301, fetch_redirect_response=False)

    def test_running_twice_changes_nothing(self):
        ensure_pages(self.site)
        pages, redirects = Page.objects.count(), Redirect.objects.count()
        ensure_pages(self.site)
        self.assertEqual((Page.objects.count(), Redirect.objects.count()), (pages, redirects))
        self.assertEqual(HomePage.objects.get(pk=self.site.root_page.pk).tiles.count(), 4)


class NewPagesTests(TestCase):
    def setUp(self):
        self.site = Site.objects.get(is_default_site=True)
        ensure_pages(self.site)
        settings = SiteSettings.for_site(self.site)
        settings.phone = "+49 157 000"
        settings.save()

    def test_home_has_hero_tiles_and_bars(self):
        html = self.client.get("/").content.decode()
        self.assertIn("Outdoor- und Werbefotografie.", html)
        for href in ['href="/foto/"', 'href="/other/#video"', 'href="/other/#social"', 'href="/about/"']:
            self.assertIn(href, html)
        self.assertIn("Eine Idee im Kopf?", html)
        self.assertIn('href="/other/#prints"', html)  # ohne Shop-Adresse
        self.assertNotIn("Lust auf ein Shooting?", html)  # kein doppelter Aufruf

        settings = SiteSettings.for_site(self.site)
        settings.shop_url = "https://northandberg.example"
        settings.save()
        self.assertIn('href="https://northandberg.example"', self.client.get("/").content.decode())

    def test_other_page_sections(self):
        html = self.client.get("/other/").content.decode()
        for anchor in ["video", "social", "cinemagramme", "prints"]:
            self.assertIn(f'id="{anchor}"', html)
        self.assertIn("Showreel kommt bald", html)

    def test_contact_page_offers_three_ways(self):
        html = self.client.get("/contact/").content.decode()
        self.assertIn('data-contact-choose="termin"', html)
        self.assertIn('href="tel:+49157000"', html)
        self.assertIn('data-contact-choose="message"', html)
        for label in ["Videocall", "Telefonat", "Vor Ort"]:
            self.assertIn(label, html)
        nav = html[html.index('id="main-nav"') : html.index("</nav>")]
        self.assertRegex(nav, r'aria-current="page">Contact</a>')
        self.assertIsInstance(OtherPage.objects.get(slug="other"), OtherPage)


class PlaceholderImagesTests(TestCase):
    def test_sets_images_once(self):
        import tempfile

        from django.test import override_settings
        from wagtail.images import get_image_model

        site = Site.objects.get(is_default_site=True)
        ensure_pages(site)
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            call_command("platzhalter_bilder", stdout=open("/dev/null", "w"))
            call_command("platzhalter_bilder", "--ersetzen", stdout=open("/dev/null", "w"))
            self.assertEqual(get_image_model().objects.count(), 7)
            home = HomePage.objects.get(pk=site.root_page.pk)
            self.assertEqual(home.hero_image.title, "Startseite: Titelbild")
            self.assertTrue(all(tile.image_id for tile in home.tiles.all()))
            self.assertIsNotNone(OtherPage.objects.get(slug="other").prints_image)
            html = self.client.get("/").content.decode()
            self.assertIn("titelbild", html)


class FilterHeroTests(TestCase):
    def test_each_filter_gets_its_own_hero(self):
        import tempfile

        from django.test import override_settings
        from taggit.models import Tag
        from wagtail.images import get_image_model

        from pages.models import LibraryFilter, LibraryPhoto, PhotoLibraryPage

        site = Site.objects.get(is_default_site=True)
        ensure_pages(site)
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            call_command("platzhalter_bilder", stdout=open("/dev/null", "w"))
            page = PhotoLibraryPage.objects.get(slug="foto")
            first, second = get_image_model().objects.order_by("pk")[:2]
            second.tags.add("Reitsport")
            LibraryPhoto.objects.create(page=page, image=first, sort_order=0)
            LibraryPhoto.objects.create(page=page, image=second, sort_order=1)
            LibraryFilter.objects.create(page=page, tag=Tag.objects.get(name="Reitsport"))

            html = self.client.get("/foto/").content.decode()
            self.assertIn('data-filter-hero=""', html)
            self.assertIn('data-filter-hero="reitsport"', html)
            self.assertIn("2 <span data-filter-count-word>Ergebnisse", html.replace("</span> <span", " <span"))
