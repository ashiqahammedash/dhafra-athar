"""Offline, schematic regional discovery. Positions are illustrative, not GPS."""
from app.models import Community, Festival, Offer
from app.services.itinerary_service import festival_profile

# Approximate relative positions in an 800 x 480 schematic, north at top.
# No geographic boundaries, roads, distances or exact festival locations implied.
POSITIONS = {
    "Al Sila": (88, 180),
    "Dalma Island": (254, 66),
    "Ghayathi": (430, 255),
    "Al Mirfa": (592, 173),
    "Madinat Zayed": (664, 315),
    "Liwa": (690, 420),
}


def build_regional_map(origin=None):
    communities = Community.query.order_by(Community.name).all()
    festivals = Festival.query.filter_by(is_demo=True).order_by(Festival.name).all()
    offers = Offer.query.filter_by(is_demo=True, active=True).all()
    counts = {}
    for offer in offers:
        if offer.business.is_demo:
            counts[offer.festival_id] = counts.get(offer.festival_id, 0) + 1
    grouped = {}
    for festival in festivals:
        grouped.setdefault(festival.community_id, []).append({
            "id": festival.id, "name": festival.name,
            "category": festival.category, "offer_count": counts.get(festival.id, 0),
            "schedule": festival_profile(festival),
        })
    result = []
    for community in communities:
        point = POSITIONS.get(community.name)
        listings = grouped.get(community.id, [])
        result.append({
            "id": community.id, "name": community.name,
            "description": community.description,
            "point": point, "festivals": listings,
            "offer_count": sum(item["offer_count"] for item in listings),
            "is_origin": bool(origin and origin.community_id == community.id),
        })
    return result
