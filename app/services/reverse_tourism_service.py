from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError

from app import db

from app.models import (
    Festival,
    ReverseTourismInterest
)


HOME_CITIES = {
    "dubai": "Dubai",
    "abu_dhabi": "Abu Dhabi",
    "sharjah": "Sharjah",
    "ajman": "Ajman",
    "al_ain": "Al Ain",
    "fujairah": "Fujairah",
    "ras_al_khaimah": "Ras Al Khaimah",
    "umm_al_quwain": "Umm Al Quwain"
}


INTEREST_CATEGORIES = {
    "traditional_crafts": {
        "label": "Traditional Handmade Crafts",
        "delivery_type": "Shared delivery or pop-up market"
    },
    "dates_food": {
        "label": "Local Dates and Food Products",
        "delivery_type": "Shared delivery"
    },
    "cultural_workshops": {
        "label": "Cultural Workshops",
        "delivery_type": "Local cultural workshop"
    },
    "gift_boxes": {
        "label": "Seasonal Gift Boxes",
        "delivery_type": "Shared delivery or pop-up market"
    }
}


FREQUENCIES = {
    "monthly": "Monthly",
    "quarterly": "Quarterly",
    "occasionally": "Occasionally"
}


class ReverseTourismError(Exception):
    pass


def register_future_interest(
    source_festival_id,
    home_city,
    interest_category,
    preferred_frequency,
    budget_aed,
    consent_given,
    visitor_key
):

    if consent_given is not True:
        raise ReverseTourismError(
            "Consent is required to register future interest."
        )

    if home_city not in HOME_CITIES:
        raise ReverseTourismError("Invalid home city.")

    if interest_category not in INTEREST_CATEGORIES:
        raise ReverseTourismError("Invalid interest category.")

    if preferred_frequency not in FREQUENCIES:
        raise ReverseTourismError("Invalid frequency.")

    if (
        not isinstance(visitor_key, str)
        or not 16 <= len(visitor_key) <= 64
    ):
        raise ReverseTourismError("Invalid visitor session.")

    if type(source_festival_id) is not int:
        raise ReverseTourismError("Invalid source festival.")

    festival = db.session.get(
        Festival, source_festival_id
    )

    if festival is None or not festival.is_demo:
        raise ReverseTourismError("Invalid source festival.")

    try:
        budget = Decimal(str(budget_aed))

        if not budget.is_finite():
            raise ValueError

        if not Decimal("1") <= budget <= Decimal("1000"):
            raise ValueError

        fils = budget * 100

        if fils != fils.to_integral_value():
            raise ValueError

        budget_fils = int(fils)

    except (InvalidOperation, ValueError, TypeError):
        raise ReverseTourismError(
            "Enter a valid budget between AED 1 and AED 1000."
        )

    existing = ReverseTourismInterest.query.filter_by(
        visitor_key=visitor_key,
        home_city=home_city,
        interest_category=interest_category
    ).first()

    if existing:
        raise ReverseTourismError(
            "You have already registered this interest."
        )

    interest = ReverseTourismInterest(
        source_festival_id=festival.id,
        home_city=home_city,
        interest_category=interest_category,
        preferred_frequency=preferred_frequency,
        budget_fils=budget_fils,
        visitor_key=visitor_key,
        consent_given=True,
        is_demo=True
    )

    try:
        db.session.add(interest)
        db.session.commit()

    except IntegrityError as error:
        db.session.rollback()

        raise ReverseTourismError(
            "This interest could not be registered."
        ) from error

    except Exception:
        db.session.rollback()
        raise

    return interest


def get_reverse_tourism_clusters():

    interests = ReverseTourismInterest.query.filter_by(
        consent_given=True,
        is_demo=True
    ).all()

    groups = {}

    for interest in interests:

        if (
            interest.home_city not in HOME_CITIES
            or interest.interest_category not in INTEREST_CATEGORIES
            or interest.preferred_frequency not in FREQUENCIES
            or not 100 <= interest.budget_fils <= 100000
            or interest.source_festival is None
            or not interest.source_festival.is_demo
        ):
            continue

        key = (
            interest.home_city,
            interest.interest_category
        )

        if key not in groups:

            category = INTEREST_CATEGORIES[
                interest.interest_category
            ]

            groups[key] = {
                "city_key": interest.home_city,
                "city": HOME_CITIES[interest.home_city],
                "category_key": interest.interest_category,
                "category": category["label"],
                "interest_count": 0,
                "potential_value_fils": 0,
                "frequency_counts": {},
                "source_festivals": {},
                "suggested_channel": category["delivery_type"]
            }

        group = groups[key]

        group["interest_count"] += 1

        group["potential_value_fils"] += (
            interest.budget_fils
        )

        frequency = FREQUENCIES[
            interest.preferred_frequency
        ]

        group["frequency_counts"][frequency] = (
            group["frequency_counts"].get(frequency, 0) + 1
        )

        source = interest.source_festival.name

        group["source_festivals"][source] = (
            group["source_festivals"].get(source, 0) + 1
        )

    clusters = []

    for group in groups.values():

        count = group["interest_count"]

        group["average_budget_fils"] = (
            group["potential_value_fils"] // count
        )

        if count >= 10:
            group["signal"] = "Strong prototype demand signal"

        elif count >= 3:
            group["signal"] = "Emerging demand"

        else:
            group["signal"] = "Early interest"

        group["is_demo"] = True

        clusters.append(group)

    return sorted(
        clusters,
        key=lambda item: (
            -item["interest_count"],
            -item["potential_value_fils"],
            item["city"],
            item["category"]
        )
    )


def get_reverse_tourism_summary():

    clusters = get_reverse_tourism_clusters()

    return {
        "total_interests": sum(
            item["interest_count"]
            for item in clusters
        ),
        "total_cities": len({
            item["city_key"]
            for item in clusters
        }),
        "total_clusters": len(clusters),
        "potential_value_fils": sum(
            item["potential_value_fils"]
            for item in clusters
        ),
        "clusters": clusters,
        "is_demo": True
    }
