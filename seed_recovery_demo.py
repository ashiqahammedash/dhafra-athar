from app import create_app, db

from app.models import Business, Offer


app = create_app()


with app.app_context():

    original = db.session.get(Offer, 1)

    if (
        original is None
        or original.title != "Traditional Sadu Weaving Workshop"
        or not original.is_demo
        or not original.business.is_demo
    ):
        raise SystemExit(
            "Original demonstration offer not found."
        )

    alternatives = [
        (
            "Madinat Heritage Weaving Studio (Demo)",
            7500,
            6
        ),
        (
            "Al Dhafra Traditional Crafts Studio (Demo)",
            8500,
            8
        ),
        (
            "Community Sadu Artisan (Demo)",
            7000,
            3
        )
    ]

    try:

        for name, price, capacity in alternatives:

            business = Business.query.filter_by(
                name=name,
                community_id=original.business.community_id
            ).one_or_none()

            if business is None:

                business = Business(
                    name=name,
                    community_id=original.business.community_id,
                    category="Traditional Crafts",
                    description=(
                        "Fictional artisan created for "
                        "Athar Recover demonstration."
                    ),
                    is_demo=True
                )

                db.session.add(business)
                db.session.flush()

            if not business.is_demo:
                raise ValueError("Non-demo business detected.")

            offer = Offer.query.filter_by(
                business_id=business.id,
                festival_id=original.festival_id,
                title=original.title
            ).one_or_none()

            if offer is None:

                offer = Offer(
                    business_id=business.id,
                    festival_id=original.festival_id,
                    title=original.title,
                    description=(
                        "Compatible Sadu weaving experience. "
                        "Simulated availability and pricing."
                    ),
                    category=original.category,
                    price_fils=price,
                    total_capacity=capacity,
                    reserved_capacity=0,
                    active=True,
                    is_demo=True
                )

                db.session.add(offer)

            if not offer.is_demo:
                raise ValueError("Non-demo offer detected.")

        db.session.commit()

        print("Recovery demonstration dataset ready.")

        for name, price, capacity in alternatives:

            print(
                name,
                "| AED", price / 100,
                "| Initial capacity:", capacity
            )

        print("Total businesses:", Business.query.count())
        print("Total offers:", Offer.query.count())

    except Exception:

        db.session.rollback()
        raise
