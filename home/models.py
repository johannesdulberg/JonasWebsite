from django.db import models
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel, MultipleChooserPanel, PageChooserPanel
from wagtail.images import get_image_model_string
from wagtail.models import Orderable, Page

from core import images as image_specs


def _image(label, help_text=""):
    return models.ForeignKey(
        get_image_model_string(),
        verbose_name=label,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text=help_text,
    )


class HomePage(Page):
    """Startseite: großes Titelbild, vier Kacheln, Kontakt-Balken und Print-Balken."""

    hero_image = _image("Titelbild", "Großes Bild ganz oben, läuft unter der Kopfleiste durch. Querformat.")
    hero_heading = models.CharField("Überschrift", max_length=120, default="Outdoor- und Werbefotografie.")
    hero_text = models.CharField("Text darunter", max_length=250, blank=True)

    contact_heading = models.CharField("Überschrift", max_length=120, default="Eine Idee im Kopf?")
    contact_text = models.CharField("Text", max_length=250, blank=True, default="Lass uns kurz darüber sprechen, kostenlos und unverbindlich.")
    contact_button = models.CharField("Text auf dem Knopf", max_length=40, default="Lass uns sprechen")
    contact_image = _image("Hintergrundbild", "Optional, wird stark abgedunkelt.")

    print_heading = models.CharField("Überschrift", max_length=120, default="Prints")
    print_text = models.CharField("Text", max_length=250, blank=True, default="Ausgewählte Motive als hochwertige Drucke.")
    print_image = _image("Hintergrundbild", "Optional, wird stark abgedunkelt.")

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [FieldPanel("hero_image"), FieldPanel("hero_heading"), FieldPanel("hero_text")],
            heading="Titelbild",
        ),
        InlinePanel("tiles", heading="Kacheln", label="Kachel", min_num=0, max_num=4),
        MultiFieldPanel(
            [FieldPanel("contact_heading"), FieldPanel("contact_text"), FieldPanel("contact_button"), FieldPanel("contact_image")],
            heading="Kontakt-Balken",
            help_text="Führt zur Kontaktseite (Einstellungen -> Kopf- und Fußzeile -> Kontakt-Aufruf).",
        ),
        MultiFieldPanel(
            [FieldPanel("print_heading"), FieldPanel("print_text"), FieldPanel("print_image")],
            heading="Print-Balken",
            help_text="Führt zum Shop (Einstellungen -> Kopf- und Fußzeile -> Shop). Ohne Shop-Adresse zum Abschnitt Prints der Other-Seite.",
        ),
    ]

    # Es gibt genau eine Startseite, direkt unter der Wurzel des Seitenbaums.
    parent_page_types = ["wagtailcore.Page"]

    class Meta:
        verbose_name = "Startseite"
        verbose_name_plural = "Startseiten"

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        from pages.models import OtherPage  # pages hängt von home ab, nicht umgekehrt

        tiles = list(self.tiles.select_related("image", "link_page"))
        for tile in tiles:
            tile.href = tile.get_href(request)
        context["tiles"] = tiles
        other = OtherPage.objects.child_of(self).live().first()
        context["prints_url"] = f"{other.get_url(request)}#prints" if other else None
        return context

    def warm_renditions(self):
        """Erzeugt die Bildgrößen der alten Galerien (aus dem Wix-Import; auf der Seite nicht mehr zu sehen)."""
        image_specs.warm(
            [item.image for item in self.top_gallery_images.select_related("image")],
            image_specs.STRIP_LARGE,
        )
        image_specs.warm(
            [item.image for item in self.bottom_gallery_images.select_related("image")],
            image_specs.STRIP_SMALL,
        )


class GalleryImage(Orderable):
    """Ein Bild in einer Galerie. Der Bildausschnitt folgt dem Fokuspunkt des Bildes."""

    image = models.ForeignKey(
        get_image_model_string(),
        verbose_name="Bild",
        on_delete=models.CASCADE,
        related_name="+",
    )

    panels = [FieldPanel("image")]

    class Meta(Orderable.Meta):
        abstract = True


class HomeTopGalleryImage(GalleryImage):
    page = ParentalKey(HomePage, on_delete=models.CASCADE, related_name="top_gallery_images")


class HomeBottomGalleryImage(GalleryImage):
    page = ParentalKey(HomePage, on_delete=models.CASCADE, related_name="bottom_gallery_images")


class HomeTile(Orderable):
    """Quadratische Kachel auf der Startseite, die auf eine Seite oder einen Abschnitt führt."""

    page = ParentalKey(HomePage, on_delete=models.CASCADE, related_name="tiles")
    title = models.CharField("Titel", max_length=40)
    image = _image("Bild", "Wird quadratisch beschnitten, der Fokuspunkt bleibt sichtbar.")
    link_page = models.ForeignKey(
        "wagtailcore.Page", verbose_name="Führt zu Seite", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    anchor = models.CharField(
        "Abschnitt", max_length=40, blank=True,
        help_text="Optional, z. B. video oder social: springt auf der Seite direkt dorthin.",
    )

    panels = [FieldPanel("title"), FieldPanel("image"), PageChooserPanel("link_page"), FieldPanel("anchor")]

    def get_href(self, request=None):
        if self.link_page is None or not self.link_page.live:
            return None
        url = self.link_page.get_url(request)
        return f"{url}#{self.anchor}" if self.anchor else url
