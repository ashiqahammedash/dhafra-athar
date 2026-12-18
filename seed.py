
from app import create_app, db
from app.models import Community, Festival, Business, Offer
from app.services.itinerary_service import FESTIVALS

app = create_app()


def seed_database():

    with app.app_context():

        # Prevent duplicate demo data
        if Community.query.first():
            print("Database already contains community data.")
            print("Seeding skipped to prevent duplicates.")
            return

        # ==========================================
        # 1. COMMUNITIES
        # ==========================================

        communities = [
            Community(
                name="Liwa",
                description="Desert tourism, date farming and heritage."
            ),
            Community(
                name="Madinat Zayed",
                description="Local commerce, heritage and traditional crafts."
            ),
            Community(
                name="Al Sila",
                description="Coastal culture and maritime traditions."
            ),
            Community(
                name="Dalma Island",
                description="Island culture and maritime heritage."
            ),
            Community(
                name="Al Mirfa",
                description="Coastal tourism and marine activities."
            ),
            Community(
                name="Ghayathi",
                description="Local culture and community experiences."
            )
        ]

        db.session.add_all(communities)
        db.session.flush()

        community_map = {
            community.name: community
            for community in communities
        }

        # ==========================================
        # 2. FESTIVALS
        # ==========================================

        festivals = [
            Festival(
                name="Liwa International Festival",
                community=community_map["Liwa"],
                category="Desert and Entertainment",
                description="Desert adventures, motorsports and heritage.",
                is_demo=True
            ),
            Festival(
                name="Al Dhafra Festival",
                community=community_map["Madinat Zayed"],
                category="Culture and Heritage",
                description="Traditional heritage and community experiences.",
                is_demo=True
            ),
            Festival(
                name="Liwa Dates Festival",
                community=community_map["Liwa"],
                category="Agriculture",
                description="Date farming and agricultural products.",
                is_demo=True
            ),
            Festival(
                name="Al Sila Marine Festival",
                community=community_map["Al Sila"],
                category="Maritime",
                description="Coastal heritage and maritime activities.",
                is_demo=True
            ),
            Festival(
                name="Historic Dalma Race Festival",
                community=community_map["Dalma Island"],
                category="Maritime Heritage",
                description="Traditional sailing and island culture.",
                is_demo=True
            ),
            Festival(
                name="Al Dhafra Maritime Festival",
                community=community_map["Al Mirfa"],
                category="Marine Activities",
                description="Coastal experiences and maritime activities.",
                is_demo=True
            )
        ]

        for festival in festivals:
            profile = FESTIVALS.get(festival.name)
            if profile:
                festival.start_date, festival.end_date = profile[2], profile[3]

        db.session.add_all(festivals)
        db.session.flush()

        festival_map = {
            festival.name: festival
            for festival in festivals
        }

        # ==========================================
        # 3. DEMONSTRATION BUSINESSES
        # ==========================================

        businesses = [
            Business(
                name="Athar Heritage Crafts (Demo)",
                community=community_map["Madinat Zayed"],
                category="Traditional Crafts",
                description="Demonstration artisan business.",
                is_demo=True
            ),
            Business(
                name="Athar Family Kitchen (Demo)",
                community=community_map["Madinat Zayed"],
                category="Traditional Food",
                description="Demonstration family-owned food business.",
                is_demo=True
            ),
            Business(
                name="Athar Date Farm (Demo)",
                community=community_map["Liwa"],
                category="Agriculture",
                description="Demonstration date farming business.",
                is_demo=True
            ),
            Business(
                name="Athar Maritime Crafts (Demo)",
                community=community_map["Dalma Island"],
                category="Maritime Heritage",
                description="Demonstration maritime craft business.",
                is_demo=True
            ),
            Business(
                name="Athar Coastal Experiences (Demo)",
                community=community_map["Al Mirfa"],
                category="Cultural Experiences",
                description="Demonstration coastal experience provider.",
                is_demo=True
            )
        ]

        db.session.add_all(businesses)
        db.session.flush()

        business_map = {
            business.name: business
            for business in businesses
        }

        # ==========================================
        # 4. FESTIVAL OFFERS
        # ==========================================

        offers = [
            Offer(
                title="Traditional Sadu Weaving Workshop",
                description=(
                    "Discover traditional weaving and create "
                    "a small handmade souvenir."
                ),
                category="Traditional Crafts",
                business=business_map[
                    "Athar Heritage Crafts (Demo)"
                ],
                festival=festival_map["Al Dhafra Festival"],
                price_fils=7500,
                total_capacity=30,
                reserved_capacity=0,
                is_demo=True
            ),
            Offer(
                title="Traditional Emirati Food Experience",
                description=(
                    "Discover traditional dishes prepared "
                    "by a local family business."
                ),
                category="Food",
                business=business_map[
                    "Athar Family Kitchen (Demo)"
                ],
                festival=festival_map["Al Dhafra Festival"],
                price_fils=6000,
                total_capacity=50,
                reserved_capacity=0,
                is_demo=True
            ),
            Offer(
                title="Handmade Heritage Gift Collection",
                description=(
                    "Explore a collection of traditional "
                    "handcrafted products."
                ),
                category="Traditional Crafts",
                business=business_map[
                    "Athar Heritage Crafts (Demo)"
                ],
                festival=festival_map["Al Dhafra Festival"],
                price_fils=12000,
                total_capacity=40,
                reserved_capacity=0,
                is_demo=True
            ),
            Offer(
                title="Liwa Date Farm Experience",
                description=(
                    "Discover date farming and explore "
                    "different varieties of dates."
                ),
                category="Agriculture",
                business=business_map[
                    "Athar Date Farm (Demo)"
                ],
                festival=festival_map["Liwa Dates Festival"],
                price_fils=5000,
                total_capacity=25,
                reserved_capacity=0,
                is_demo=True
            ),
            Offer(
                title="Traditional Dhow Craft Workshop",
                description=(
                    "Discover maritime craftsmanship "
                    "through a model dhow workshop."
                ),
                category="Maritime Heritage",
                business=business_map[
                    "Athar Maritime Crafts (Demo)"
                ],
                festival=festival_map[
                    "Historic Dalma Race Festival"
                ],
                price_fils=9000,
                total_capacity=20,
                reserved_capacity=0,
                is_demo=True
            ),
            Offer(
                title="Coastal Heritage Experience",
                description=(
                    "Explore coastal culture and "
                    "traditional maritime stories."
                ),
                category="Cultural Experiences",
                business=business_map[
                    "Athar Coastal Experiences (Demo)"
                ],
                festival=festival_map[
                    "Al Dhafra Maritime Festival"
                ],
                price_fils=10000,
                total_capacity=30,
                reserved_capacity=0,
                is_demo=True
            )
        ]

        db.session.add_all(offers)
        db.session.commit()

        print("--------------------------------")
        print("DHAFRA ATHAR - DATABASE SEEDING")
        print("--------------------------------")
        print("Communities:", Community.query.count())
        print("Festivals:", Festival.query.count())
        print("Businesses:", Business.query.count())
        print("Offers:", Offer.query.count())
        print("--------------------------------")
        print("Database populated successfully.")


if __name__ == "__main__":
    seed_database()
