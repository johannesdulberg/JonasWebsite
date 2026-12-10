"""Bringt den Seitenbaum auf den aktuellen Stand (siehe pages/setup.py).

    docker compose exec web python manage.py update_structure

Läuft bei jedem Start des Containers mit (docker-entrypoint.sh). Legt fehlende
Seiten an, benennt Booking in Contact um und zieht Video und Social zurück.
Überschreibt keine Inhalte.
"""

from django.core.management.base import BaseCommand
from wagtail.models import Site

from pages.setup import ensure_pages


class Command(BaseCommand):
    help = "Bringt den Seitenbaum auf den aktuellen Stand."

    def handle(self, *args, **options):
        site = Site.objects.filter(is_default_site=True).first()
        if site is None:
            self.stdout.write("Keine Standard-Site, nichts zu tun.")
            return
        ensure_pages(site, log=self.stdout.write)
