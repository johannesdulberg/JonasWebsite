"""Freie Zeiten für die Terminbuchung.

Freie Zeiten = Arbeitszeiten minus belegte Termine aus einem Google-Kalender.
Den Kalender liest der Server über die geheime iCal-Adresse (BOOKING_ICS_URL in
der .env, nur lesend). An den Browser gehen ausschließlich freie Uhrzeiten,
nie Titel, Orte oder Teilnehmer der Termine.

Ohne BOOKING_ICS_URL (z. B. auf dem Laptop) gelten nur die Arbeitszeiten.
"""

import logging
import os
import urllib.request
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events
from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)

TZ = ZoneInfo("Europe/Berlin")

# Arbeitszeiten: Wochentage (1 = Montag) und Zeitfenster.
WORKDAYS = {1, 2, 3, 4, 5}
WINDOWS = [(time(9, 0), time(12, 0)), (time(13, 0), time(17, 0))]
STEP_MINUTES = 30  # Abstand der angebotenen Zeiten und Länge eines Blocks
WEEKS_AHEAD = 6
MIN_LEAD = timedelta(hours=1)  # frühester Termin ab jetzt

FETCH_TIMEOUT = 10  # Sekunden
MAX_ICS_BYTES = 5 * 1024 * 1024
CACHE_FRESH = 5 * 60  # so lange gilt ein Abruf als aktuell
CACHE_FALLBACK = 24 * 60 * 60  # so lange wird bei Fehlern der letzte Stand genutzt


class CalendarUnavailable(Exception):
    """Kalender nicht abrufbar und kein älterer Stand vorhanden."""


def ics_url():
    return os.environ.get("BOOKING_ICS_URL", "").strip()


def fetch_ics(url):
    request = urllib.request.Request(url, headers={"User-Agent": "jonaswebsite-booking"})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT) as response:
        data = response.read(MAX_ICS_BYTES + 1)
    if len(data) > MAX_ICS_BYTES:
        raise ValueError("Kalenderdatei zu groß")
    return data


def load_ics():
    """ICS-Daten mit Cache. Bei Fehlern der letzte gute Stand, sonst CalendarUnavailable."""
    fresh = cache.get("booking:ics:fresh")
    if fresh is not None:
        return fresh
    try:
        data = fetch_ics(ics_url())
        icalendar.Calendar.from_ical(data)  # nur gültige Daten cachen
    except Exception as error:
        # Die URL selbst nie ins Log schreiben, sie ist geheim.
        logger.warning("Kalender nicht abrufbar: %s", type(error).__name__)
        fallback = cache.get("booking:ics:fallback")
        if fallback is None:
            raise CalendarUnavailable from error
        cache.set("booking:ics:fresh", fallback, 60)  # nicht bei jeder Anfrage neu versuchen
        return fallback
    cache.set("booking:ics:fresh", data, CACHE_FRESH)
    cache.set("booking:ics:fallback", data, CACHE_FALLBACK)
    return data


def _as_datetime(value):
    """Termingrenze als Zeitpunkt in Europe/Berlin."""
    if isinstance(value, datetime):
        if value.tzinfo is None:  # "floating" Zeit ohne Zeitzone
            return value.replace(tzinfo=TZ)
        return value.astimezone(TZ)
    # Ganztägig: DTEND ist laut Standard schon der Folgetag (exklusiv).
    return datetime.combine(value, time(0), tzinfo=TZ)


def busy_intervals(ics_data, start, end):
    """Belegte Zeiträume [(von, bis), …] zwischen start und end."""
    calendar = icalendar.Calendar.from_ical(ics_data)
    busy = []
    for event in recurring_ical_events.of(calendar).between(start, end):
        if str(event.get("TRANSP", "OPAQUE")).upper() == "TRANSPARENT":
            continue  # in Google als "Verfügbar" markiert
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        dtstart = event.get("DTSTART")
        if dtstart is None:
            continue
        begin = _as_datetime(dtstart.dt)
        if event.get("DTEND") is not None:
            finish = _as_datetime(event["DTEND"].dt)
        elif event.get("DURATION") is not None:
            finish = begin + event["DURATION"].dt
        elif isinstance(dtstart.dt, datetime):
            finish = begin  # Termin ohne Dauer blockiert nichts
        else:
            finish = begin + timedelta(days=1)  # Ganztägig ohne Ende: ein Tag
        if finish > begin:
            busy.append((begin, finish))
    return busy


def free_slots(busy, now=None):
    """Freie Startzeiten je Tag: {"2026-12-08": ["09:00", …], …}."""
    now = (now or timezone.now()).astimezone(TZ)
    earliest = now + MIN_LEAD
    step = timedelta(minutes=STEP_MINUTES)
    first_day = now.date()
    days = {}
    for offset in range(WEEKS_AHEAD * 7 + 1):
        day = first_day + timedelta(days=offset)
        if day.isoweekday() not in WORKDAYS:
            continue
        slots = []
        for window_start, window_end in WINDOWS:
            slot = datetime.combine(day, window_start, tzinfo=TZ)
            limit = datetime.combine(day, window_end, tzinfo=TZ)
            while slot + step <= limit:
                slot_end = slot + step
                taken = any(b_start < slot_end and slot < b_end for b_start, b_end in busy)
                if slot >= earliest and not taken:
                    slots.append(slot.strftime("%H:%M"))
                slot += step
        if slots:
            days[day.isoformat()] = slots
    return days


def compute_days(now=None):
    now = (now or timezone.now()).astimezone(TZ)
    busy = []
    if ics_url():
        start = datetime.combine(now.date(), time(0), tzinfo=TZ)
        end = start + timedelta(days=WEEKS_AHEAD * 7 + 2)
        busy = busy_intervals(load_ics(), start, end)
    return free_slots(busy, now)


@require_GET
def slots_view(request):
    try:
        days = compute_days()
    except CalendarUnavailable:
        return JsonResponse({"error": "calendar_unavailable"}, status=503)
    except Exception:
        # Lieber keine Zeiten anbieten als womöglich belegte.
        logger.exception("Freie Zeiten konnten nicht berechnet werden")
        return JsonResponse({"error": "calendar_unavailable"}, status=503)
    response = JsonResponse({"days": days})
    response["Cache-Control"] = "no-store"
    return response
