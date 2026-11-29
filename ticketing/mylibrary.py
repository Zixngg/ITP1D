"""
Group 13
Wang Zixing (1011872)
Tan Zi Ning (1011991)
Ng Jun Hao (1011764)
"""
# Prices and booking costs for Tales of Lanfang.
from decimal import Decimal, ROUND_HALF_UP

# Both tabs use the prices below.
TICKET_PRICES = {
    "adult": 10,
    "child": 5,
    "audio_guide": 3,
    "express_multiplier": 2,
    "tour": {"None": 0, "Half day": 15, "Full day": 25},
    "period_discount": {"Peak": 0, "Off-Peak": 10},  # Discount in percent.
    "family_discount": 15,  # Discount in percent.
}
MAX_ADULTS_PER_CHILD = 4
MAX_PEOPLE_PER_GUIDE = 15
VISIT_PERIOD_LABELS = {
    "Off-Peak": "Monday-Thursday, excluding Public Holidays",
    "Peak": "Friday-Sunday and all Public Holidays",
}


def check_quantity(value):
    # Allow zero and positive whole numbers.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("Quantities must be non-negative whole numbers.")
    return value


def round_money(value):
    # Round to the nearest cent, with halves rounded up.
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_ticket_price(category, ticket_type="Peak", express=False):
    price = Decimal(str(TICKET_PRICES[category]))
    if express:
        price *= TICKET_PRICES["express_multiplier"]
    discount = Decimal(str(TICKET_PRICES["period_discount"][ticket_type])) / 100
    return round_money(price * (1 - discount))


def get_ticket_subtotals(adults, children):
    # Work out the adult and child ticket costs separately.
    adult_total = check_quantity(adults) * TICKET_PRICES["adult"]
    child_total = check_quantity(children) * TICKET_PRICES["child"]
    return adult_total, child_total


def get_audio_guide_cost(items):
    # Charge for each audio guide rented.
    return check_quantity(items) * TICKET_PRICES["audio_guide"]


def count_family_adults(adults, children):
    # Count the adults on the family rate and the adults on the standard rate.
    adults = check_quantity(adults)
    children = check_quantity(children)
    # Each child can bring up to four adults under the family rate.
    family_adults = min(adults, MAX_ADULTS_PER_CHILD * children)
    if children == 0 or family_adults + children < 3:
        return 0, adults
    return family_adults, adults - family_adults


def can_get_family_discount(adults, children):
    # The family rate needs at least three visitors, including one child.
    family_adults, _ = count_family_adults(adults, children)
    return children >= 1 and family_adults + children >= 3


def count_tour_guides(people):
    people = check_quantity(people)
    # Add another guide if anyone is left over.
    full_groups = people // MAX_PEOPLE_PER_GUIDE
    if people % MAX_PEOPLE_PER_GUIDE:
        return full_groups + 1
    return full_groups


def get_booking_costs(adults, children, rental=0, ticket_type="Peak",
                      express=False, family=False, tour="None",
                      express_adults=0, express_children=0):
    # Add up the tickets, discounts, rentals, and tours.
    adult_total, child_total = get_ticket_subtotals(adults, children)
    guides_cost = get_audio_guide_cost(rental)
    if adults + children == 0:
        raise ValueError("Please select at least one ticket.")
    if ticket_type not in TICKET_PRICES["period_discount"]:
        raise ValueError("Please select a valid visit period.")
    if tour not in TICKET_PRICES["tour"]:
        raise ValueError("Please select a valid tour duration.")
    if family and not can_get_family_discount(adults, children):
        raise ValueError("Family tickets require at least 3 people, including at least 1 child.")

    # If everyone wants express, upgrade every ticket.
    if express:
        express_adults, express_children = adults, children
    check_quantity(express_adults)
    check_quantity(express_children)
    if express_adults > adults or express_children > children:
        raise ValueError("Express quantities cannot exceed the corresponding ticket quantities.")
    basic_total = round_money(adult_total + child_total)

    # Add the extra charge for express tickets.
    upgrade_multiplier = TICKET_PRICES["express_multiplier"] - 1
    period_rate = Decimal(str(TICKET_PRICES["period_discount"][ticket_type]))
    express_base = express_adults * TICKET_PRICES["adult"] + express_children * TICKET_PRICES["child"]
    express_cost = round_money(express_base * upgrade_multiplier)
    admission = basic_total + express_cost
    period_discount = round_money(admission * period_rate / 100)
    admission -= period_discount  # Take off the off-peak discount first.

    # Work out which tickets get the family discount.
    family_discount = round_money(0)
    if family:
        # We only need the number of adults who get the discount.
        family_adults, _ = count_family_adults(adults, children)
        family_express_adults = min(express_adults, family_adults)
        family_basic = family_adults * TICKET_PRICES["adult"] + children * TICKET_PRICES["child"]
        family_express_base = (family_express_adults * TICKET_PRICES["adult"] + express_children * TICKET_PRICES["child"])
        family_upgrade = round_money(family_express_base * upgrade_multiplier)
        family_admission = round_money(family_basic) + family_upgrade
        family_period = round_money(family_admission * period_rate / 100)
        family_admission -= family_period
        family_discount = round_money(family_admission * Decimal(str(TICKET_PRICES["family_discount"])) / 100)
    admission -= family_discount
    guide_count = 0
    if tour != "None":
        guide_count = count_tour_guides(adults + children)
    tour_cost = round_money(TICKET_PRICES["tour"][tour] * guide_count)
    rental_cost = round_money(guides_cost)
    # Use minus signs for discounts in the price breakdown.
    return {
        "Adult tickets": round_money(adult_total),
        "Child tickets": round_money(child_total),
        "Basic ticket total": basic_total,
        "Express upgrade": express_cost,
        "Off-peak discount": -period_discount,
        "Family discount": -family_discount,
        "Admission total": admission,
        "Audio guides": rental_cost,
        "Group tour": tour_cost,
        "Total to pay": admission + rental_cost + tour_cost,
    }
