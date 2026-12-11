from django.db import models
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel, MultipleChooserPanel
from wagtail.fields import RichTextField
from wagtail.images import get_image_model_string
from wagtail.models import Orderable, Page

from core import images as image_specs

# Erlaubte Formatierungen in kurzen Texten: nur das Nötigste.
SIMPLE_FEATURES = ["bold", "italic", "link"]
# In langen Texten (Impressum) zusätzlich Überschriften und Listen.
LONG_FEATURES = ["h2", "h3", "bold", "italic", "link", "ol", "ul"]


class PhotoLibraryPage(Page):
    """Foto-Bibliothek: alle Fotos auf einer Seite, oben Filter nach Tags.

    Die Tags stehen am Bild selbst (Bilder -> Bild bearbeiten -> Tags). Welche
    Tags als Filter erscheinen und in welcher Reihenfolge, legt die Seite fest.
    Ohne aktiven Filter zeigt sie alle Fotos gemischt.
    """

    intro = RichTextField("Einleitung", blank=True, features=SIMPLE_FEATURES)
    hero_image = models.ForeignKey(
        get_image_model_string(),
        verbose_name="Titelbild",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Breites Bild hinter der Überschrift bei \"Alle\". Leer: das erste Foto der Bibliothek. Jeder Filter kann ein eigenes haben.",
    )

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        FieldPanel("hero_image"),
        InlinePanel(
            "filters",
            heading="Filter",
            label="Filter",
            help_text="Tags, nach denen Besucher filtern können. Ein Bild erscheint unter einem Filter, wenn es diesen Tag trägt.",
        ),
        MultipleChooserPanel("photos", heading="Fotos", label="Foto", chooser_field_name="image"),
    ]

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    class Meta:
        verbose_name = "Foto-Bibliothek"
        verbose_name_plural = "Foto-Bibliotheken"

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        filters = list(self.filters.select_related("tag"))
        photos = list(image_specs.with_renditions(self.photos.all()).prefetch_related("image__tags"))
        filter_slugs = {f.tag.slug for f in filters}
        for photo in photos:
            photo.tag_slugs = sorted({tag.slug for tag in photo.image.tags.all()} & filter_slugs)

        # Mit ?tag=... funktioniert der Filter auch ohne JavaScript und als teilbarer Link.
        active = request.GET.get("tag", "")
        if active not in filter_slugs:
            active = ""
        for photo in photos:
            photo.visible = not active or active in photo.tag_slugs

        visible_count = sum(photo.visible for photo in photos)
        # Titelbilder: eins für "Alle" und eins je Filter. Ohne eigene Wahl das erste passende Foto.
        heroes = [("", self.hero_image or next((photo.image for photo in photos), None))]
        for f in filters:
            first = next((photo.image for photo in photos if f.tag.slug in photo.tag_slugs), None)
            heroes.append((f.tag.slug, f.hero_image or first))
        heroes = [{"slug": slug, "image": image, "active": slug == active} for slug, image in heroes if image]
        context.update(
            filters=filters, photos=photos, active_filter=active, visible_count=visible_count, heroes=heroes
        )
        return context

    def warm_renditions(self):
        image_specs.warm([item.image for item in self.photos.select_related("image")], image_specs.GRID)


class LibraryFilter(Orderable):
    page = ParentalKey(PhotoLibraryPage, on_delete=models.CASCADE, related_name="filters")
    tag = models.ForeignKey("taggit.Tag", verbose_name="Tag", on_delete=models.CASCADE, related_name="+")
    label = models.CharField(
        "Beschriftung", max_length=40, blank=True, help_text="Leer lassen, um den Namen des Tags zu zeigen."
    )
    hero_image = models.ForeignKey(
        get_image_model_string(),
        verbose_name="Titelbild",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Erscheint oben, wenn dieser Filter gewählt ist. Leer: das erste Foto mit diesem Tag.",
    )

    panels = [FieldPanel("tag"), FieldPanel("label"), FieldPanel("hero_image")]

    class Meta(Orderable.Meta):
        verbose_name = "Filter"
        verbose_name_plural = "Filter"

    @property
    def name(self):
        return self.label or self.tag.name


class LibraryPhoto(Orderable):
    page = ParentalKey(PhotoLibraryPage, on_delete=models.CASCADE, related_name="photos")
    image = models.ForeignKey(
        get_image_model_string(), verbose_name="Foto", on_delete=models.CASCADE, related_name="+"
    )

    panels = [FieldPanel("image")]


class AboutPage(Page):
    """Vorstellung mit Text und Porträt."""

    image = models.ForeignKey(
        get_image_model_string(),
        verbose_name="Porträt",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    body = RichTextField("Text", blank=True, features=SIMPLE_FEATURES)

    content_panels = Page.content_panels + [FieldPanel("image"), FieldPanel("body")]

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    class Meta:
        verbose_name = "About-Seite"
        verbose_name_plural = "About-Seiten"

    def warm_renditions(self):
        if self.image:
            self.image.get_renditions(*image_specs.PORTRAIT)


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


def _video(label, help_text="MP4-Datei, unter Dokumente hochladen."):
    return models.ForeignKey(
        "wagtaildocs.Document",
        verbose_name=label,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text=help_text,
    )


class OtherPage(Page):
    """Alles außer Fotografie: Video, Social, Cinemagramme und Prints.

    Jeder Abschnitt hat einen Anker (#video, #social, #cinemagramme, #prints),
    die Kacheln der Startseite springen direkt dorthin.
    """

    intro = RichTextField("Einleitung", blank=True, features=SIMPLE_FEATURES)

    video_text = RichTextField("Text", blank=True, features=SIMPLE_FEATURES)
    video_showreel = _video("Showreel")
    video_poster = _image("Standbild", "Erscheint, bevor das Video startet.")

    social_text = RichTextField("Text", blank=True, features=SIMPLE_FEATURES)
    social_showreel = _video("Showreel", "MP4-Datei im Hochformat, unter Dokumente hochladen.")
    social_poster = _image("Standbild", "Erscheint, bevor das Video startet.")

    cinemagram_text = RichTextField("Text", blank=True, features=SIMPLE_FEATURES)

    prints_text = RichTextField("Text", blank=True, features=SIMPLE_FEATURES)
    prints_image = _image("Bild")

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        MultiFieldPanel(
            [FieldPanel("video_text"), FieldPanel("video_showreel"), FieldPanel("video_poster")],
            heading="Video",
        ),
        MultiFieldPanel(
            [FieldPanel("social_text"), FieldPanel("social_showreel"), FieldPanel("social_poster")],
            heading="Social",
        ),
        FieldPanel("cinemagram_text", heading="Cinemagramme: Text"),
        InlinePanel("cinemagrams", heading="Cinemagramme", label="Cinemagramm"),
        MultiFieldPanel(
            [FieldPanel("prints_text"), FieldPanel("prints_image")],
            heading="Prints",
            help_text="Der Knopf führt zum Shop (Einstellungen -> Kopf- und Fußzeile -> Shop).",
        ),
    ]

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    class Meta:
        verbose_name = "Other-Seite"
        verbose_name_plural = "Other-Seiten"

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["cinemagrams"] = self.cinemagrams.select_related("video", "poster")
        context["sections"] = [
            ("video", "Video"), ("social", "Social"), ("cinemagramme", "Cinemagramme"), ("prints", "Prints"),
        ]
        return context


class Cinemagram(Orderable):
    """Kurzes Video in Dauerschleife, ohne Ton, startet von selbst."""

    page = ParentalKey(OtherPage, on_delete=models.CASCADE, related_name="cinemagrams")
    video = models.ForeignKey(
        "wagtaildocs.Document",
        verbose_name="Video",
        on_delete=models.CASCADE,
        related_name="+",
        help_text="Kurze MP4-Datei, ohne Ton.",
    )
    poster = _image("Standbild", "Erscheint, solange das Video lädt.")
    caption = models.CharField("Bildunterschrift", max_length=150, blank=True)

    panels = [FieldPanel("video"), FieldPanel("poster"), FieldPanel("caption")]


class BookingPage(Page):
    """Kontaktseite: Termin vereinbaren, anrufen oder Nachricht schreiben.

    Die Texte stehen vorerst im Template, die freien Zeiten liefert
    pages/booking.py. E-Mail und Telefon kommen aus Einstellungen ->
    Kopf- und Fußzeile.
    """

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    class Meta:
        verbose_name = "Kontaktseite"
        verbose_name_plural = "Kontaktseiten"

    # Arten von Terminen: (Wert im Formular, Anzeige).
    BOOKING_TYPES = [("video", "Videocall"), ("phone", "Telefonat"), ("onsite", "Vor Ort")]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["booking_types"] = self.BOOKING_TYPES
        return context


class StandardPage(Page):
    """Reine Textseite, zum Beispiel Impressum und Datenschutz."""

    body = RichTextField("Text", blank=True, features=LONG_FEATURES)

    content_panels = Page.content_panels + [FieldPanel("body")]

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    class Meta:
        verbose_name = "Textseite"
        verbose_name_plural = "Textseiten"
