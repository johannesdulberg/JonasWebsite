"""Die Seitenstruktur: welche Seiten es unter Home gibt und von welchem Typ.

Wird von seed_site (Grundgerüst) und import_wix (Inhalte) benutzt.
"""

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Page

from core.models import SiteSettings
from home.models import HomePage, HomeTile

from .models import AboutPage, BookingPage, OtherPage, PhotoLibraryPage, StandardPage

# (Titel, Slug, im Menü anzeigen, Seitentyp). Reihenfolge = Reihenfolge im Menü.
PAGES = [
    ("Foto", "foto", True, PhotoLibraryPage),
    ("Other", "other", True, OtherPage),
    ("About", "about", True, AboutPage),
    ("Contact", "contact", True, BookingPage),
    ("Impressum", "impressum", False, StandardPage),
]


# Kacheln der Startseite: (Titel, Slug der Zielseite, Abschnitt).
TILES = [("Foto", "foto", ""), ("Video", "other", "video"), ("Social", "other", "social"), ("About", "about", "")]

# Seiten, die es früher gab: Slug -> wohin die alte Adresse weiterleitet.
RETIRED = {"video": "/other/#video", "social": "/other/#social"}


def _redirect(site, old_path, page=None, link=""):
    """Weiterleitung von einer alten Adresse, falls noch keine existiert."""
    old_path = Redirect.normalise_path(old_path)
    if not Redirect.objects.filter(old_path=old_path, site=site).exists():
        Redirect.objects.create(old_path=old_path, site=site, redirect_page=page, redirect_link=link)


def restructure(site, log=lambda message: None):
    """Umbau von Foto/Video/Social/Booking/About auf Foto/Other/About/Contact.

    Booking wird zu Contact (Inhalt bleibt). Video und Social werden
    zurückgezogen (nicht gelöscht) und leiten auf die Abschnitte der
    Other-Seite weiter. Läuft beliebig oft, ohne etwas doppelt zu tun.
    """
    home = site.root_page
    children = {child.slug: child for child in home.get_children()}

    booking = children.get("booking")
    if booking is not None and "contact" not in children and isinstance(booking.specific, BookingPage):
        page = booking.specific
        page.title, page.slug, page.draft_title = "Contact", "contact", "Contact"
        if page.seo_title == "Booking":
            page.seo_title = ""
        revision = page.save_revision(log_action=True)
        if page.live:
            revision.publish()
        _redirect(site, "/booking/", page=Page.objects.get(pk=page.pk))
        log("Booking heißt jetzt Contact (/contact/), /booking/ leitet weiter.")

    for slug, target in RETIRED.items():
        page = children.get(slug)
        if page is None or not isinstance(page.specific, StandardPage):
            continue
        if page.live or page.show_in_menus:
            page = page.specific
            page.show_in_menus = False
            page.save()
            if page.live:
                page.unpublish(log_action=True)
            log(f"Seite /{slug}/ zurückgezogen, leitet auf {target} weiter.")
        _redirect(site, f"/{slug}/", link=target)


@transaction.atomic
def ensure_pages(site, log=lambda message: None):
    """Sorgt dafür, dass alle Seiten mit dem richtigen Typ existieren.

    Gibt ein Wörterbuch Slug -> Seite zurück. Platzhalter aus der Anfangszeit
    (als es nur den Typ Startseite gab) werden durch den richtigen Typ ersetzt.
    Seiten, die schon den richtigen Typ haben, bleiben unangetastet.
    """
    restructure(site, log)
    home = Page.objects.get(pk=site.root_page.pk)
    result = {}

    for title, slug, in_menu, model in PAGES:
        existing = home.get_children().filter(slug=slug).first()
        if existing is not None:
            try:
                specific = existing.specific
            except ObjectDoesNotExist:
                # Halb angelegte Seite aus einem abgebrochenen Lauf: neu anlegen.
                title, in_menu = existing.title, existing.show_in_menus
                # Erst zum einfachen Seitentyp machen, sonst sucht Wagtail beim
                # Löschen nach den fehlenden Daten des eigentlichen Typs.
                Page.objects.filter(pk=existing.pk).update(content_type=ContentType.objects.get_for_model(Page))
                Page.objects.get(pk=existing.pk).delete()
                log(f"Unvollständige Seite repariert: {title}")
                home = Page.objects.get(pk=home.pk)
                result[slug] = home.add_child(instance=model(title=title, slug=slug, show_in_menus=in_menu))
                continue
            if isinstance(specific, model):
                result[slug] = specific
                continue
            if not isinstance(specific, HomePage):
                # Jemand hat hier bewusst etwas anderes angelegt: nicht anfassen.
                log(f"Seite /{slug}/ hat einen anderen Typ ({specific._meta.verbose_name}), übersprungen.")
                continue
            title, in_menu = existing.title, existing.show_in_menus
            existing.delete()
            log(f"Platzhalter ersetzt: {title}")
        else:
            log(f"Seite angelegt: {title}")

        # Nach dem Löschen ist die im Speicher gehaltene Elternseite veraltet.
        home = Page.objects.get(pk=home.pk)
        result[slug] = home.add_child(instance=model(title=title, slug=slug, show_in_menus=in_menu))

    # Reihenfolge im Seitenbaum = Reihenfolge im Menü. Neue und ersetzte Seiten
    # hängen zunächst am Ende; wenn die Reihenfolge nicht stimmt, der Reihe nach
    # ans Ende schieben. Seiten, die nicht in der Liste stehen, bleiben davor.
    wanted = [slug for _title, slug, _in_menu, _model in PAGES if slug in result]
    current = [child.slug for child in Page.objects.get(pk=home.pk).get_children() if child.slug in result]
    if current != wanted:
        for slug in wanted:
            Page.objects.get(pk=result[slug].pk).move(Page.objects.get(pk=home.pk), pos="last-child")
            result[slug] = result[slug].__class__.objects.get(pk=result[slug].pk)

    # Der Impressum-Link der Fußzeile zeigte ggf. auf den gelöschten Platzhalter.
    settings = SiteSettings.for_site(site)
    if settings.legal_page_id is None and "impressum" in result:
        settings.legal_page = Page.objects.get(pk=result["impressum"].pk)
        settings.save()
    if settings.booking_page_id is None and "contact" in result:
        settings.booking_page = Page.objects.get(pk=result["contact"].pk)
        settings.save()

    ensure_tiles(site, result)
    return result


def ensure_tiles(site, pages):
    """Legt die vier Kacheln der Startseite an, solange es noch keine gibt."""
    home = site.root_page.specific
    if not isinstance(home, HomePage) or home.tiles.exists():
        return
    for order, (title, slug, anchor) in enumerate(TILES):
        if slug in pages:
            HomeTile.objects.create(
                page=home, sort_order=order, title=title,
                link_page=Page.objects.get(pk=pages[slug].pk), anchor=anchor,
            )
