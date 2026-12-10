// Kontaktseite: drei Wege oben (Termin, Anrufen, Nachricht). Ein Klick auf
// Termin oder Nachricht klappt den jeweiligen Bereich darunter auf.
(() => {
    const cards = document.querySelectorAll("[data-contact-choose]");
    const panels = document.querySelectorAll("[data-contact-panel]");
    cards.forEach((card) => {
        card.addEventListener("click", () => {
            const name = card.dataset.contactChoose;
            cards.forEach((other) => other.setAttribute("aria-pressed", String(other === card)));
            panels.forEach((panel) => { panel.hidden = panel.dataset.contactPanel !== name; });
            const panel = document.querySelector(`[data-contact-panel="${name}"]`);
            panel.scrollIntoView({ behavior: "smooth", block: "start" });
        });
    });
    // Direktlink, z. B. /contact/#kontakt-nachricht
    const target = location.hash && document.querySelector(`[aria-controls="${location.hash.slice(1)}"]`);
    if (target) target.click();
})();

// Terminbuchung.
//
// Die freien Zeiten liefert der Server unter data-slots-url (Arbeitszeiten minus
// belegte Termine im Kalender, siehe pages/booking.py), als
// {"days": {"2026-12-08": ["09:00", "09:30", …], …}}. Gebucht wird noch nichts.
(() => {
    const root = document.querySelector("[data-booking]");
    if (!root) return;

    const $ = (selector) => root.ownerDocument.querySelector(selector);
    const status = root.querySelector("[data-booking-status]");

    const today = new Date();
    today.setHours(0, 0, 0, 0);
    let lastDay = new Date(today);
    let freeDays = {}; // "2026-12-08" -> [540, 570, …] (Minuten seit Mitternacht)

    const isoWeekday = (date) => ((date.getDay() + 6) % 7) + 1;
    const sameDay = (a, b) => a && b && a.toDateString() === b.toDateString();
    const pad = (n) => String(n).padStart(2, "0");
    const isoDate = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
    const fmtTime = (minutes) => `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}`;
    const fmtDay = (date) => date.toLocaleDateString("de-DE", { weekday: "long", day: "numeric", month: "long" });

    const slotsFor = (date) => (date && freeDays[isoDate(date)]) || [];

    let month = new Date(today.getFullYear(), today.getMonth(), 1);
    let chosenDay = null;
    let chosenTime = null;

    const toggles = {};
    root.ownerDocument.querySelectorAll("[data-booking-toggle]").forEach((button) => {
        toggles[button.dataset.bookingToggle] = button;
    });
    const panel = (name) => root.ownerDocument.querySelector(`[data-booking-panel="${name}"]`);
    const setOpen = (name, open) => {
        toggles[name].setAttribute("aria-expanded", String(open));
        panel(name).toggleAttribute("data-open", open);
    };
    const isOpen = (name) => toggles[name].getAttribute("aria-expanded") === "true";

    // ---------------------------------------------------------------- Kalender
    const renderCalendar = () => {
        $("[data-booking-month-label]").textContent = month.toLocaleDateString("de-DE", { month: "long", year: "numeric" });
        const days = $("[data-booking-days]");
        days.replaceChildren();
        const offset = isoWeekday(month) - 1;
        for (let i = 0; i < offset; i += 1) days.append(document.createElement("span"));

        const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
        for (let d = 1; d <= count; d += 1) {
            const date = new Date(month.getFullYear(), month.getMonth(), d);
            const free = slotsFor(date).length > 0;
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = d;
            button.disabled = !free;
            button.setAttribute("aria-label", fmtDay(date));
            const selected = sameDay(date, chosenDay);
            button.className = "aspect-square rounded-full text-sm transition-colors " + (
                selected ? "bg-accent text-ink font-medium"
                    : free ? "font-medium hover:bg-white/10"
                        : "text-ink/25 cursor-default");
            if (sameDay(date, today) && !selected) button.classList.add("underline", "underline-offset-4");
            button.addEventListener("click", () => chooseDay(date));
            days.append(button);
        }

        const first = new Date(today.getFullYear(), today.getMonth(), 1);
        const last = new Date(lastDay.getFullYear(), lastDay.getMonth(), 1);
        root.querySelector('[data-booking-month="-1"]').disabled = month <= first;
        root.querySelector('[data-booking-month="1"]').disabled = month >= last;
    };

    root.querySelectorAll("[data-booking-month]").forEach((button) => {
        button.addEventListener("click", () => {
            month = new Date(month.getFullYear(), month.getMonth() + Number(button.dataset.bookingMonth), 1);
            renderCalendar();
        });
    });

    // ------------------------------------------------------------------ Zeiten
    const renderSlots = () => {
        const box = $("[data-booking-slots]");
        box.replaceChildren();
        slotsFor(chosenDay).forEach((t) => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = fmtTime(t);
            const selected = t === chosenTime;
            button.className = "rounded-md border py-2.5 text-sm transition-colors " + (
                selected ? "border-accent bg-accent text-ink font-medium" : "border-line hover:border-ink");
            button.addEventListener("click", () => chooseTime(t));
            box.append(button);
        });
    };

    const update = () => {
        const dayLabel = $("[data-booking-day-label]");
        dayLabel.textContent = chosenDay ? fmtDay(chosenDay) : "Tag wählen";
        dayLabel.classList.toggle("text-muted", !chosenDay);

        const timeLabel = $("[data-booking-time-label]");
        timeLabel.textContent = chosenTime !== null ? `${fmtTime(chosenTime)} Uhr` : chosenDay ? "Uhrzeit wählen" : "Erst einen Tag wählen";
        timeLabel.classList.toggle("text-muted", chosenTime === null);
        toggles.slots.disabled = !chosenDay;

        $("[data-booking-next]").disabled = chosenTime === null;
    };

    const chooseDay = (date) => {
        if (!sameDay(date, chosenDay)) chosenTime = null;
        chosenDay = date;
        renderCalendar();
        renderSlots();
        update();
        setOpen("calendar", false);
        setOpen("slots", true);
    };

    const chooseTime = (t) => {
        chosenTime = t;
        renderSlots();
        update();
        setOpen("slots", false);
        $("[data-booking-next]").focus();
    };

    toggles.calendar.addEventListener("click", () => {
        const open = !isOpen("calendar");
        setOpen("calendar", open);
        if (open) setOpen("slots", false);
    });
    toggles.slots.addEventListener("click", () => {
        const open = !isOpen("slots");
        setOpen("slots", open);
        if (open) setOpen("calendar", false);
    });

    // ------------------------------------------------------------- Art des Termins
    // Videocall braucht eine E-Mail (für den Link), Telefonat eine Nummer, vor Ort optional einen Ort.
    let chosenType = null;
    const fields = (name) => root.querySelector(`[data-booking-field="${name}"]`);
    root.querySelectorAll('input[name="booking-type"]').forEach((radio) => {
        radio.addEventListener("change", () => {
            chosenType = radio;
            root.querySelector("[data-booking-schedule]").hidden = false;
            root.querySelector("[data-booking-type-label]").textContent = radio.dataset.label;
            const type = radio.value;
            fields("email").hidden = type !== "video";
            fields("email").querySelector("input").required = type === "video";
            fields("location").hidden = type !== "onsite";
            fields("phone").querySelector("input").required = type === "phone";
            fields("phone").querySelector("[data-optional]").hidden = type === "phone";
        });
    });

    // ------------------------------------------------------------- Schritt 2
    const step1 = root.querySelector('[data-booking-step="1"]');
    const step2 = root.querySelector('[data-booking-step="2"]');
    $("[data-booking-next]").addEventListener("click", () => {
        $("[data-booking-summary]").textContent = `${fmtDay(chosenDay)}, ${fmtTime(chosenTime)} Uhr`;
        step1.hidden = true;
        step2.hidden = false;
        step2.querySelector("input").focus();
    });
    root.querySelector("[data-booking-back]").addEventListener("click", () => {
        step2.hidden = true;
        step1.hidden = false;
    });
    step2.addEventListener("submit", (event) => {
        event.preventDefault();
        if (!chosenType) return;
        root.querySelector("[data-booking-note]").hidden = false;
    });

    // Den ersten Monat mit freien Tagen zeigen (am Monatsende ist das der nächste).
    const start = () => {
        const firstFree = new Date(today);
        while (firstFree <= lastDay && !slotsFor(firstFree).length) firstFree.setDate(firstFree.getDate() + 1);
        month = new Date(firstFree.getFullYear(), firstFree.getMonth(), 1);
        renderCalendar();
        update();
    };

    const setStatus = (text) => {
        status.textContent = text;
        status.hidden = !text;
    };

    toggles.calendar.disabled = true;
    fetch(root.dataset.slotsUrl, { headers: { Accept: "application/json" } })
        .then((response) => (response.ok ? response.json() : Promise.reject(response.status)))
        .then((data) => {
            Object.entries(data.days || {}).forEach(([day, times]) => {
                freeDays[day] = times.map((t) => {
                    const [h, m] = t.split(":").map(Number);
                    return h * 60 + m;
                });
                const [y, mo, d] = day.split("-").map(Number);
                const date = new Date(y, mo - 1, d);
                if (date > lastDay) lastDay = date;
            });
            toggles.calendar.disabled = false;
            setStatus(Object.keys(freeDays).length ? "" : "Gerade sind keine Termine frei. Schreib uns gern eine Nachricht.");
            start();
        })
        .catch(() => {
            setStatus("Freie Termine können gerade nicht geladen werden. Schreib uns gern eine Nachricht.");
            start();
        });
})();
