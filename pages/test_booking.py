from datetime import datetime
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from pages import booking

# Montag, 7. Dezember 2026, 06:00 Uhr in Berlin (Winterzeit, UTC+1)
NOW = datetime(2026, 12, 7, 6, 0, tzinfo=booking.TZ)
START = datetime(2026, 12, 7, tzinfo=booking.TZ)
END = datetime(2026, 12, 21, tzinfo=booking.TZ)


def ics(*events):
    body = "\r\n".join(events)
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//DE\r\n"
        f"{body}\r\nEND:VCALENDAR\r\n"
    ).encode()


def event(uid, *lines):
    return "\r\n".join(["BEGIN:VEVENT", f"UID:{uid}", "DTSTAMP:20261201T000000Z", *lines, "END:VEVENT"])


def slots(data, now=NOW):
    return booking.free_slots(booking.busy_intervals(data, START, END), now)


ALL_DAY_SLOTS = 14  # 9–12 und 13–17 Uhr im 30-Minuten-Takt


class FreeSlotsTests(SimpleTestCase):
    def test_working_hours_without_calendar(self):
        days = booking.free_slots([], NOW)
        self.assertEqual(len(days["2026-12-07"]), ALL_DAY_SLOTS)
        self.assertEqual(days["2026-12-07"][0], "09:00")
        self.assertEqual(days["2026-12-07"][-1], "16:30")
        self.assertNotIn("2026-12-12", days)  # Samstag
        self.assertNotIn("2026-12-13", days)  # Sonntag

    def test_min_lead_time_today(self):
        days = booking.free_slots([], datetime(2026, 12, 7, 10, 10, tzinfo=booking.TZ))
        self.assertEqual(days["2026-12-07"][0], "11:30")

    def test_event_blocks_overlapping_slots(self):
        days = slots(ics(event("a", "DTSTART;TZID=Europe/Berlin:20261208T100000",
                               "DTEND;TZID=Europe/Berlin:20261208T111500", "SUMMARY:Geheim")))
        tue = days["2026-12-08"]
        self.assertIn("09:30", tue)
        self.assertNotIn("10:00", tue)
        self.assertNotIn("11:00", tue)  # bis 11:15 belegt
        self.assertIn("11:30", tue)

    def test_utc_times_are_converted(self):
        # 08:00 UTC = 09:00 Berlin
        days = slots(ics(event("u", "DTSTART:20261208T080000Z", "DTEND:20261208T083000Z")))
        self.assertNotIn("09:00", days["2026-12-08"])
        self.assertIn("09:30", days["2026-12-08"])

    def test_weekly_recurring_event(self):
        days = slots(ics(event("r", "DTSTART;TZID=Europe/Berlin:20261201T090000",
                               "DTEND;TZID=Europe/Berlin:20261201T100000", "RRULE:FREQ=WEEKLY")))
        for tuesday in ("2026-12-08", "2026-12-15"):
            self.assertNotIn("09:00", days[tuesday])
            self.assertNotIn("09:30", days[tuesday])
            self.assertIn("10:00", days[tuesday])
        self.assertIn("09:00", days["2026-12-09"])

    def test_all_day_event_blocks_whole_day(self):
        days = slots(ics(event("d", "DTSTART;VALUE=DATE:20261209", "DTEND;VALUE=DATE:20261210")))
        self.assertNotIn("2026-12-09", days)
        self.assertIn("2026-12-10", days)

    def test_free_and_cancelled_events_do_not_block(self):
        days = slots(ics(
            event("t", "DTSTART;TZID=Europe/Berlin:20261208T090000",
                  "DTEND;TZID=Europe/Berlin:20261208T170000", "TRANSP:TRANSPARENT"),
            event("c", "DTSTART;TZID=Europe/Berlin:20261209T090000",
                  "DTEND;TZID=Europe/Berlin:20261209T170000", "STATUS:CANCELLED"),
        ))
        self.assertEqual(len(days["2026-12-08"]), ALL_DAY_SLOTS)
        self.assertEqual(len(days["2026-12-09"]), ALL_DAY_SLOTS)


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class SlotsViewTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_without_calendar_url(self):
        with mock.patch.dict("os.environ", {"BOOKING_ICS_URL": ""}):
            response = self.client.get("/api/booking-slots/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("days", response.json())

    def test_only_free_times_reach_the_browser(self):
        data = ics(event("a", "DTSTART;TZID=Europe/Berlin:20261208T100000",
                         "DTEND;TZID=Europe/Berlin:20261208T110000",
                         "SUMMARY:Arzttermin", "LOCATION:Musterstraße 1", "ATTENDEE:mailto:x@example.com"))
        with mock.patch.dict("os.environ", {"BOOKING_ICS_URL": "https://example.com/secret.ics"}), \
                mock.patch.object(booking, "fetch_ics", return_value=data) as fetch:
            response = self.client.get("/api/booking-slots/")
            self.client.get("/api/booking-slots/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(fetch.call_count, 1)  # zweiter Aufruf aus dem Cache
        body = response.content.decode()
        for secret in ("Arzttermin", "Musterstraße", "example.com", "secret"):
            self.assertNotIn(secret, body)

    def test_unreachable_calendar_offers_no_times(self):
        with mock.patch.dict("os.environ", {"BOOKING_ICS_URL": "https://example.com/secret.ics"}), \
                mock.patch.object(booking, "fetch_ics", side_effect=OSError("down")), \
                self.assertLogs("pages.booking", "WARNING") as logs:
            response = self.client.get("/api/booking-slots/")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("secret", " ".join(logs.output))

    def test_last_good_calendar_is_used_when_fetch_fails(self):
        data = ics(event("a", "DTSTART;VALUE=DATE:20261209", "DTEND;VALUE=DATE:20261210"))
        with mock.patch.dict("os.environ", {"BOOKING_ICS_URL": "https://example.com/secret.ics"}):
            with mock.patch.object(booking, "fetch_ics", return_value=data):
                self.client.get("/api/booking-slots/")
            cache.delete("booking:ics:fresh")
            with mock.patch.object(booking, "fetch_ics", side_effect=OSError("down")), \
                    self.assertLogs("pages.booking", "WARNING"):
                response = self.client.get("/api/booking-slots/")
        self.assertEqual(response.status_code, 200)
