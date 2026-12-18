"""Deterministic same-day itinerary feasibility for the explicitly simulated pilot.

Dates, venue labels, session times and transfer allowances are illustrative,
not actual festival listings, GPS coordinates, route results or traffic data.
All inputs and time calculations are in UAE local time (UTC+04:00).
"""
from dataclasses import dataclass
from datetime import date, time

DEMO_FIRST = date(2026, 12, 18)
DEMO_LAST = date(2027, 7, 31)
WINDOW_FIELDS = ("visit_date", "arrival", "leave_origin", "deadline")

# community, illustrative venue, first date, last date, daily opening/closing
# These are invented calendar fixtures, not published festival dates.
FESTIVALS = {
    "Liwa International Festival": ("Liwa", "Liwa festival site (demo)", date(2026, 12, 18), date(2027, 1, 3), 600, 1260),
    "Al Dhafra Festival": ("Madinat Zayed", "Madinat Zayed heritage venue (demo)", date(2026, 12, 18), date(2026, 12, 24), 660, 1140),
    "Al Sila Marine Festival": ("Al Sila", "Al Sila waterfront site (demo)", date(2027, 4, 9), date(2027, 4, 11), 540, 1140),
    "Al Dhafra Maritime Festival": ("Al Mirfa", "Al Mirfa waterfront site (demo)", date(2027, 4, 10), date(2027, 4, 13), 600, 1200),
    "Historic Dalma Race Festival": ("Dalma Island", "Dalma Island maritime site (demo)", date(2027, 4, 10), date(2027, 4, 13), 540, 1080),
    "Liwa Dates Festival": ("Liwa", "Liwa dates exhibition site (demo)", date(2027, 7, 16), date(2027, 7, 24), 600, 1140),
}

# Explicit fixture allowances for mainland transfers, not actual route durations.
# Dalma crossings intentionally remain unknown (no ferry timetable).
_ROAD = {
    ("Liwa", "Madinat Zayed"): (60, 15),
    ("Liwa", "Al Mirfa"): (120, 15),
    ("Liwa", "Al Sila"): (210, 15),
    ("Madinat Zayed", "Al Mirfa"): (75, 15),
    ("Madinat Zayed", "Al Sila"): (180, 15),
    ("Al Mirfa", "Al Sila"): (150, 15),
}
TRANSFERS = dict(_ROAD)
TRANSFERS.update({(b, a): minutes for (a, b), minutes in _ROAD.items()})
TRANSFERS.update({(c, c): (15, 10) for c in ("Liwa", "Madinat Zayed", "Al Mirfa", "Al Sila")})

# One repeated daily slot per seeded offer. All nine are dated by their festival.
# Keyed by all three attributes so another product from the same artisan cannot
# accidentally inherit a weaving workshop's session.
SLOT_TITLE = "Traditional Sadu Weaving Workshop"
OFFER_SLOTS = {
    ("Al Dhafra Festival", "Athar Heritage Crafts (Demo)", SLOT_TITLE): (900, 960),
    ("Al Dhafra Festival", "Madinat Heritage Weaving Studio (Demo)", SLOT_TITLE): (810, 870),
    ("Al Dhafra Festival", "Al Dhafra Traditional Crafts Studio (Demo)", SLOT_TITLE): (930, 990),
    ("Al Dhafra Festival", "Community Sadu Artisan (Demo)", SLOT_TITLE): (1050, 1110),
    ("Al Dhafra Festival", "Athar Family Kitchen (Demo)", "Traditional Emirati Food Experience"): (1020, 1080),
    ("Al Dhafra Festival", "Athar Heritage Crafts (Demo)", "Handmade Heritage Gift Collection"): (975, 1005),
    ("Liwa Dates Festival", "Athar Date Farm (Demo)", "Liwa Date Farm Experience"): (690, 780),
    ("Historic Dalma Race Festival", "Athar Maritime Crafts (Demo)", "Traditional Dhow Craft Workshop"): (840, 930),
    ("Al Dhafra Maritime Festival", "Athar Coastal Experiences (Demo)", "Coastal Heritage Experience"): (960, 1050),
}

class ItineraryError(ValueError):
    pass

def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"

def parse_clock(value):
    try:
        if not isinstance(value, str) or len(value) != 5 or value[2] != ":":
            raise ValueError()
        parsed = time.fromisoformat(value)
        if parsed.tzinfo or parsed.second or parsed.microsecond:
            raise ValueError()
        return parsed.hour * 60 + parsed.minute
    except (ValueError, TypeError):
        raise ItineraryError("Enter valid times in HH:MM format.") from None

@dataclass(frozen=True)
class VisitWindow:
    day: date
    arrival: int
    leave_origin: int
    deadline: int

    @classmethod
    def parse(cls, data):
        try:
            day = date.fromisoformat(data.get("visit_date", ""))
        except (ValueError, TypeError):
            raise ItineraryError("Choose a valid demo visit date.") from None
        result = cls(day, *(parse_clock(data.get(k)) for k in WINDOW_FIELDS[1:]))
        result.validate()
        return result

    def validate(self):
        if not DEMO_FIRST <= self.day <= DEMO_LAST:
            raise ItineraryError("The illustrative calendar covers 18 December 2026 through 31 July 2027 only.")
        if not 0 <= self.arrival < self.leave_origin < self.deadline < 1440:
            raise ItineraryError("Arrival, departure from the first festival and the end of your regional visit must be in chronological order.")

    def values(self):
        return dict(visit_date=self.day.isoformat(), arrival=clock(self.arrival),
                    leave_origin=clock(self.leave_origin), deadline=clock(self.deadline))


def festival_profile(festival):
    profile = FESTIVALS.get(festival.name)
    if not festival.is_demo or not profile or festival.community.name != profile[0]:
        return None
    community, venue, first, last, opens, closes = profile
    # Fresh seeds populate the existing date columns. Older demo DBs without
    # dates use the same catalogue, so no destructive migration is needed.
    stored_first = getattr(festival, "start_date", None)
    stored_last = getattr(festival, "end_date", None)
    if stored_first and stored_last and DEMO_FIRST <= stored_first <= stored_last <= DEMO_LAST:
        first, last = stored_first, stored_last
    return dict(community=community, venue=venue, first=first, last=last,
                date_label=f"{first:%d %b %Y} – {last:%d %b %Y}",
                opens=opens, closes=closes, hours=f"{clock(opens)}–{clock(closes)}")


def offer_profile(offer):
    destination = festival_profile(offer.festival)
    if (not destination or not offer.is_demo or not offer.business.is_demo or
            offer.business.community.name != destination["community"]):
        return None
    slot = OFFER_SLOTS.get((offer.festival.name, offer.business.name, offer.title))
    if not slot or not destination["opens"] <= slot[0] < slot[1] <= destination["closes"]:
        return None
    return dict(destination=destination, start=slot[0], end=slot[1],
                hours=f"{clock(slot[0])}–{clock(slot[1])}")


def validate_origin(source, window):
    window.validate()
    profile = festival_profile(source)
    if not profile:
        raise ItineraryError("No demo calendar is configured for this originating festival.")
    if not profile["first"] <= window.day <= profile["last"]:
        raise ItineraryError(f"The starting festival is outside its simulated dates: {profile['date_label']}.")
    if not profile["opens"] <= window.arrival < window.leave_origin <= profile["closes"]:
        raise ItineraryError("Your planned visit to the first festival is outside its illustrative opening hours.")
    return profile


def evaluate(source, offer, window):
    """Return date, route and time feasibility; capacity is a separate check."""
    origin = validate_origin(source, window)
    destination = festival_profile(offer.festival)
    result = dict(fits=False, label="Schedule unknown", reason="No supported demo session.",
                  slot_start=None, slot_end=None, session_label=None, travel=None,
                  buffer=None, earliest=None, destination=destination)
    session = offer_profile(offer)
    if not session or not offer.active or offer.festival.id == source.id:
        return result
    start, end = session["start"], session["end"]
    result.update(slot_start=start, slot_end=end, session_label=session["hours"])
    # Non-overlapping dates are future opportunities, never same-day bookings.
    if window.day < destination["first"]:
        result.update(label="Future festival", reason=f"This festival starts on {destination['first']:%d %b %Y}; it cannot be reached as a same-day session.")
        return result
    if window.day > destination["last"]:
        result.update(label="Festival ended", reason=f"This simulated festival ended on {destination['last']:%d %b %Y}.")
        return result
    transfer = TRANSFERS.get((origin["community"], destination["community"]))
    if not transfer:
        result.update(label="Transfer not verified", reason="No demo travel allowance is configured for this route. Island crossings require a confirmed ferry timetable; no arrival time is assumed.")
        return result
    travel, buffer = transfer
    earliest = window.leave_origin + travel + buffer
    # A transfer that spills into the next day cannot meet a same-day slot.
    earliest_label = clock(earliest) if earliest < 1440 else f"{clock(earliest % 1440)} next day"
    result.update(travel=travel, buffer=buffer, earliest=earliest_label)
    if earliest > start:
        result.update(label="Time conflict", reason=f"Estimated earliest arrival is {earliest_label}, after the session starts at {clock(start)}.")
    elif end > window.deadline:
        result.update(label="Finishes too late", reason=f"The session ends at {clock(end)}, after your stated deadline of {clock(window.deadline)}.")
    else:
        result.update(fits=True, label="Fits your itinerary",
                      reason=f"Estimated arrival {earliest_label} is before or at the session start; it finishes by your deadline.")
    return result


def require_fit(source, offer, window):
    result = evaluate(source, offer, window)
    if not result["fits"]:
        raise ItineraryError(result["reason"])
    return result


def attach_itinerary(demand, window, result):
    from app import db
    from app.models import RequestItinerary
    db.session.add(RequestItinerary(
        demand_request_id=demand.id, visit_date=window.day,
        arrival=window.arrival, leave_origin=window.leave_origin,
        deadline=window.deadline, session_start=result["slot_start"],
        session_end=result["slot_end"], travel_minutes=result["travel"],
        buffer_minutes=result["buffer"],
    ))
