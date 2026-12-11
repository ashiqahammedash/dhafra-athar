import re

from collections import defaultdict

from sqlalchemy.exc import IntegrityError

from app import db

from app.models import (
    DiscoveryInterest,
    Community,
    Festival,
    Offer,
    Business
)


EXPERIENCES = {

    "pottery": {
        "label": "Traditional Pottery Making",
        "keywords": ["pottery", "ceramics", "clay making"]
    },

    "sadu": {
        "label": "Traditional Sadu Weaving",
        "keywords": ["sadu weaving", "sadu"]
    },

    "cooking": {
        "label": "Traditional Emirati Cooking",
        "keywords": ["cooking", "cooking workshop"]
    },

    "date_farming": {
        "label": "Date Farming Experience",
        "keywords": ["date farm", "date harvesting"]
    },

    "maritime": {
        "label": "Traditional Maritime Crafts",
        "keywords": ["dhow", "maritime crafts"]
    },

    "palm_weaving": {
        "label": "Palm Frond Weaving",
        "keywords": ["palm weaving", "palm frond", "khoos"]
    }

}


class DiscoveryError(Exception):
    pass


def matching_offers(experience_key, community_id):

    if experience_key not in EXPERIENCES:
        raise DiscoveryError("Unknown experience.")

    keywords = EXPERIENCES[experience_key]["keywords"]

    offers = (
        Offer.query
        .join(Business)
        .filter(
            Business.community_id == community_id,
            Business.is_demo.is_(True),
            Offer.is_demo.is_(True),
            Offer.active.is_(True)
        )
        .all()
    )

    matches = []

    for offer in offers:

        title = offer.title.casefold()

        if any(keyword in title for keyword in keywords):

            matches.append(offer)

    return matches


def register_interest(
    source_festival_id,
    community_id,
    experience_key,
    quantity,
    budget_aed,
    consent_given,
    visitor_key
):

    if consent_given is not True:
        raise DiscoveryError("Your consent is required.")

    if experience_key not in EXPERIENCES:
        raise DiscoveryError("Choose a valid experience.")

    if not isinstance(visitor_key, str) or not (
        16 <= len(visitor_key) <= 64
    ):
        raise DiscoveryError("Invalid visitor session.")

    source = db.session.get(
        Festival, source_festival_id
    )

    community = db.session.get(
        Community, community_id
    )

    if not source or not source.is_demo or not community:

        raise DiscoveryError(
            "Choose a valid festival and community."
        )

    quantity_text = str(quantity).strip()

    if not re.fullmatch(r"[0-9]{1,2}", quantity_text):

        raise DiscoveryError("Invalid participant count.")

    quantity = int(quantity_text)

    if not 1 <= quantity <= 10:

        raise DiscoveryError(
            "Choose between 1 and 10 participants."
        )

    budget_text = str(budget_aed).strip()

    if not re.fullmatch(
        r"[0-9]{1,4}([.][0-9]{1,2})?",
        budget_text
    ):
        raise DiscoveryError("Invalid estimated budget.")

    whole, _, fraction = budget_text.partition(".")

    budget_fils = (
        int(whole) * 100
        + int((fraction + "00")[:2])
    )

    if not 1 <= budget_fils <= 100000:

        raise DiscoveryError(
            "Budget must be between AED 0.01 and 1,000."
        )

    if matching_offers(experience_key, community_id):

        raise DiscoveryError(
            "A matching experience is already listed. "
            "Please explore the existing offers."
        )

    existing = DiscoveryInterest.query.filter_by(
        visitor_key=visitor_key,
        community_id=community_id,
        experience_key=experience_key
    ).first()

    if existing:

        raise DiscoveryError(
            "You have already registered this interest."
        )

    interest = DiscoveryInterest(
        source_festival_id=source_festival_id,
        community_id=community_id,
        experience_key=experience_key,
        quantity=quantity,
        budget_fils=budget_fils,
        visitor_key=visitor_key,
        consent_given=True,
        is_demo=True
    )

    try:

        db.session.add(interest)
        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        existing = DiscoveryInterest.query.filter_by(
            visitor_key=visitor_key,
            community_id=community_id,
            experience_key=experience_key
        ).first()

        if existing:

            raise DiscoveryError(
                "You have already registered this interest."
            )

        raise

    return interest


def get_emerging_opportunities():

    interests = DiscoveryInterest.query.filter_by(
        consent_given=True,
        is_demo=True
    ).all()

    groups = {}

    for item in interests:

        if item.experience_key not in EXPERIENCES:
            continue

        key = (
            item.community_id,
            item.experience_key
        )

        if key not in groups:

            groups[key] = {
                "experience_key": item.experience_key,
                "experience":
                    EXPERIENCES[item.experience_key]["label"],
                "community": item.community.name,
                "community_id": item.community_id,
                "interest_count": 0,
                "participants": 0,
                "potential_value_fils": 0,
                "sources": defaultdict(int)
            }

        group = groups[key]

        group["interest_count"] += 1

        group["participants"] += item.quantity

        group["potential_value_fils"] += (
            item.potential_value_fils
        )

        group["sources"][
            item.source_festival.name
        ] += 1

    opportunities = []

    for group in groups.values():

        group["average_budget_fils"] = (
            group["potential_value_fils"]
            // group["participants"]
        )

        group["sources"] = dict(group["sources"])

        if matching_offers(
            group["experience_key"],
            group["community_id"]
        ):

            group["signal"] = "Matching supply now listed"

        elif group["interest_count"] >= 3:

            group["signal"] = "Emerging demand"

        else:

            group["signal"] = "Early interest"

        opportunities.append(group)

    return sorted(
        opportunities,
        key=lambda item: (
            -item["participants"],
            -item["potential_value_fils"],
            item["experience"]
        )
    )
