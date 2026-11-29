"""Pricing catalogue and calculations for Tales of Lanfang bookings."""
from decimal import Decimal, ROUND_HALF_UP  # Use exact decimal arithmetic for money.

# Change prices here so the information page and booking use the same rates.
PRICES = {
    "adult": 10,  # Standard peak admission for ages 13 and above.
    "child": 5,  # Standard peak admission for ages 12 and below.
    "audio_guide": 3,  # Rental charge per audio guide.
    "express_multiplier": 2,  # Express admission costs twice standard admission.
    "tour": {"None": 0, "Half day": 15, "Full day": 25},  # Charge per tour guide.
    "period_discount": {"Peak": 0, "Off-Peak": 10},  # Percentage off admission.
    "family_discount": 15,  # Percentage off eligible family admission.
}
CHILD_MAX_AGE = 12  # Inclusive upper age for a child ticket.
MAX_ADULTS_PER_CHILD = 4  # Family tickets allow at most 4 adults for each child.
MAX_PEOPLE_PER_GUIDE = 15  # Each tour guide can accompany at most 15 visitors.
VISIT_DAYS = {
    "Off-Peak": "Monday-Thursday, excluding Public Holidays",
    "Peak": "Friday-Sunday and all Public Holidays",
}


def _quantity(value):
    # Ticket and rental quantities must be whole numbers of zero or more.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("Quantities must be non-negative whole numbers.")
    return value


def _money(value):
    # Round to cents using conventional half-up rounding.
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def admission_price(category, ticket_type="Peak", express=False):
    price = Decimal(str(PRICES[category]))
    if express:
        price *= PRICES["express_multiplier"]
    discount = Decimal(str(PRICES["period_discount"][ticket_type])) / 100
    return _money(price * (1 - discount))


def calculate_total(adults, children):
    """Keep the original helper returning basic adult and child subtotals."""
    adult_total = _quantity(adults) * PRICES["adult"]
    child_total = _quantity(children) * PRICES["child"]
    return adult_total, child_total


def audio_guides(items):
    """Calculate the rental cost for the requested number of audio guides."""
    return _quantity(items) * PRICES["audio_guide"]


def family_group(adults, children):
    """Return family-rate adults and leftover adults who pay the standard price."""
    adults = _quantity(adults)
    children = _quantity(children)
    # Each child can bring up to four adults under the family rate.
    family_adults = min(adults, MAX_ADULTS_PER_CHILD * children)
    if children == 0 or family_adults + children < 3:
        return 0, adults
    return family_adults, adults - family_adults


def family_eligible(adults, children):
    """A family unit needs at least three visitors and at least one child."""
    family_adults, _extra_adults = family_group(adults, children)
    return children >= 1 and family_adults + children >= 3


def tour_guides_needed(people):
    """Round up so any remaining visitors receive another tour guide."""
    people = _quantity(people)
    # Count the full groups, then add a guide for any visitors left over.
    full_groups = people // MAX_PEOPLE_PER_GUIDE
    if people % MAX_PEOPLE_PER_GUIDE:
        return full_groups + 1
    return full_groups


def calculate_booking(adults, children, rental=0, ticket_type="Peak",
                      express=False, family=False, tour="None",
                      express_adults=0, express_children=0):
    """Calculate admission, discounts, rentals and guided tour costs."""
    adult_total, child_total = calculate_total(adults, children)
    guides_cost = audio_guides(rental)
    if adults + children == 0:
        raise ValueError("Please select at least one ticket.")
    if ticket_type not in PRICES["period_discount"]:
        raise ValueError("Please select a valid visit period.")
    if tour not in PRICES["tour"]:
        raise ValueError("Please select a valid tour duration.")
    if family and not family_eligible(adults, children):
        raise ValueError("Family tickets require at least 3 people, including at least 1 child.")

    # Upgrading the whole booking sets both express counts to the ticket counts.
    if express:
        express_adults, express_children = adults, children
    _quantity(express_adults)
    _quantity(express_children)
    if express_adults > adults or express_children > children:
        raise ValueError("Express quantities cannot exceed the corresponding ticket quantities.")
    basic_total = _money(adult_total + child_total)

    # Standard admission is already included, so add only the express upgrade.
    upgrade_multiplier = PRICES["express_multiplier"] - 1
    period_rate = Decimal(str(PRICES["period_discount"][ticket_type]))
    express_base = express_adults * PRICES["adult"] + express_children * PRICES["child"]
    express_cost = _money(express_base * upgrade_multiplier)
    admission = basic_total + express_cost
    period_discount = _money(admission * period_rate / 100)
    admission -= period_discount  # Apply the visit-period discount first.

    # Calculate savings only on the tickets covered by the family rate.
    family_discount = _money(0)
    if family:
        # family_group returns two counts. This calculation only uses the first.
        family_adults, _extra_adults = family_group(adults, children)
        family_express_adults = min(express_adults, family_adults)
        family_basic = family_adults * PRICES["adult"] + children * PRICES["child"]
        family_express_base = (family_express_adults * PRICES["adult"] + express_children * PRICES["child"])
        family_upgrade = _money(family_express_base * upgrade_multiplier)
        family_admission = _money(family_basic) + family_upgrade
        family_period = _money(family_admission * period_rate / 100)
        family_admission -= family_period
        family_discount = _money(family_admission * Decimal(str(PRICES["family_discount"])) / 100)
    admission -= family_discount  # Family savings apply only to covered visitors.
    guide_count = 0
    if tour != "None":
        guide_count = tour_guides_needed(adults + children)
    tour_cost = _money(PRICES["tour"][tour] * guide_count)  # Charge for every needed guide.
    rental_cost = _money(guides_cost)
    # The booking summary reads these amounts by name. Savings appear as negatives.
    return {
        "Adult tickets": _money(adult_total),
        "Child tickets": _money(child_total),
        "Basic ticket total": basic_total,
        "Express upgrade": express_cost,
        "Off-peak discount": -period_discount,
        "Family discount": -family_discount,
        "Admission total": admission,
        "Audio guides": rental_cost,
        "Group tour": tour_cost,
        "Total to pay": admission + rental_cost + tour_cost,
    }
