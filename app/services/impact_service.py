from app.models import (
    DemandRequest,
    RecoveryTransfer,
    Transaction
)


def get_regional_impact():

    demands = {
        item.id: item
        for item in DemandRequest.query.all()
    }

    transfers = RecoveryTransfer.query.all()

    transactions = {
        item.pass_id: item
        for item in Transaction.query.all()
    }

    outgoing = {
        item.original_demand_id: item.replacement_demand_id
        for item in transfers
    }

    incoming = {
        item.replacement_demand_id: item.original_demand_id
        for item in transfers
    }

    metrics = {
        "total_demand_records": 0,
        "unique_opportunities": 0,
        "original_demand_value_fils": 0,
        "pending_requests": 0,
        "pending_value_fils": 0,
        "confirmed_requests": 0,
        "confirmed_value_fils": 0,
        "unmet_requests": 0,
        "unmet_value_fils": 0,
        "completed_experiences": 0,
        "completed_value_fils": 0,
        "participants_served": 0,
        "recovery_transfers": 0,
        "recovery_journeys": 0,
        "recovered_confirmed": 0,
        "recovered_completed": 0,
        "recovered_completed_value_fils": 0,
        "recovered_original_value_fils": 0,
        "businesses_benefited": 0,
        "communities_benefited": 0,
        "excluded_records": 0
    }

    demo_ids = {
        item.id
        for item in demands.values()
        if item.is_demo
    }

    metrics["total_demand_records"] = len(demo_ids)

    roots = [
        item for item in demands.values()
        if item.is_demo and item.id not in incoming
    ]

    counted = set()
    businesses = set()
    communities = set()
    flows = {}
    journeys = []

    for root in roots:

        current = root
        chain = [root.id]
        valid = True

        # Follow transfers to the final request.
        # Never count intermediate requests separately.

        while current.id in outgoing:

            next_id = outgoing[current.id]

            if next_id in chain or next_id not in demands:
                valid = False
                break

            replacement = demands[next_id]

            if (
                current.status != "transferred"
                or not replacement.is_demo
                or replacement.quantity != root.quantity
                or replacement.source_festival_id
                    != root.source_festival_id
                or replacement.destination_festival_id
                    != root.destination_festival_id
            ):
                valid = False
                break

            chain.append(next_id)
            current = replacement

        if not valid or counted.intersection(chain):
            continue

        if current.status not in (
            "requested",
            "confirmed",
            "unmet",
            "recovery_proposed",
            "redeemed"
        ):
            continue

        recovered = len(chain) > 1

        value = current.potential_value_fils

        transaction = None

        if current.status == "redeemed":

            athar_pass = current.athar_pass

            if not athar_pass:
                continue

            transaction = transactions.get(
                athar_pass.id
            )

            if (
                athar_pass.status != "redeemed"
                or not transaction
                or not transaction.is_demo
                or transaction.verification_status
                    != "simulated"
                or transaction.completed_at is None
                or transaction.amount_fils != value
            ):
                continue

        counted.update(chain)

        metrics["unique_opportunities"] += 1

        metrics["original_demand_value_fils"] += (
            root.potential_value_fils
        )

        metrics["recovery_transfers"] += (
            len(chain) - 1
        )

        if recovered:
            metrics["recovery_journeys"] += 1

        if current.status == "requested":

            metrics["pending_requests"] += 1
            metrics["pending_value_fils"] += value

        elif current.status == "confirmed":

            metrics["confirmed_requests"] += 1
            metrics["confirmed_value_fils"] += value

            if recovered:
                metrics["recovered_confirmed"] += 1

        elif current.status in (
            "unmet", "recovery_proposed"
        ):

            metrics["unmet_requests"] += 1
            metrics["unmet_value_fils"] += value

        elif current.status == "redeemed":

            completed_value = transaction.amount_fils

            metrics["completed_experiences"] += 1

            metrics["completed_value_fils"] += (
                completed_value
            )

            metrics["participants_served"] += (
                current.quantity
            )

            business = current.offer.business

            community = business.community

            businesses.add(business.id)
            communities.add(community.id)

            if recovered:

                metrics["recovered_completed"] += 1

                metrics[
                    "recovered_completed_value_fils"
                ] += completed_value

                metrics[
                    "recovered_original_value_fils"
                ] += root.potential_value_fils

            key = (
                root.source_festival_id,
                community.id
            )

            if key not in flows:

                flows[key] = {
                    "origin": root.source_festival.name,
                    "destination": community.name,
                    "experiences": 0,
                    "participants": 0,
                    "value_fils": 0,
                    "recovered_experiences": 0,
                    "recovered_value_fils": 0
                }

            flow = flows[key]

            flow["experiences"] += 1

            flow["participants"] += current.quantity

            flow["value_fils"] += completed_value

            if recovered:
                flow["recovered_experiences"] += 1
                flow["recovered_value_fils"] += completed_value

        journeys.append({
            "original_id": root.id,
            "current_id": current.id,
            "transfer_count": len(chain) - 1,
            "origin": root.source_festival.name,
            "destination":
                current.offer.business.community.name,
            "business": current.offer.business.name,
            "quantity": current.quantity,
            "original_value_fils":
                root.potential_value_fils,
            "current_value_fils": value,
            "status": current.status,
            "recovered": recovered
        })

    metrics["businesses_benefited"] = len(businesses)

    metrics["communities_benefited"] = len(communities)

    metrics["excluded_records"] = len(
        demo_ids - counted
    )

    return {
        "metrics": metrics,
        "flows": sorted(
            flows.values(),
            key=lambda item: (
                -item["value_fils"],
                item["origin"],
                item["destination"]
            )
        ),
        "journeys": sorted(
            journeys,
            key=lambda item: item["original_id"],
            reverse=True
        )
    }
