"""
Group 13
Wang Zixing (1011872)
Tan Zi Ning (1011991)
Ng Jun Hao (1011764)
"""
# Show the ticket information and booking tabs in Streamlit.
import streamlit as st

from visit_calendar import get_default_date, get_singapore_date, show_visit_calendar, get_visit_period


DEFAULT_BOOKING_VALUES = {
    "adults": 0,
    "children": 0,
    "family": False,
    "express_adults": 0,
    "express_children": 0,
    "rental": 0,
    "tour": "None",
}
BOOKING_FIELDS = list(DEFAULT_BOOKING_VALUES) + ["visit_date", "visit_calendar_year", "visit_calendar_month"]


def show_ticket_page(mylibrary):
    st.set_page_config(page_title="Tales of Lanfang Tickets", layout="wide")
    st.title("Tales of Lanfang Tickets")
    info_tab, booking_tab = st.tabs(["Prices and visit information", "Book tickets"])
    with info_tab:
        show_ticket_info(mylibrary)
    with booking_tab:
        # If checkout has started, show it in the booking tab.
        if "checkout_booking" in st.session_state:
            show_checkout()
        else:
            show_booking_form(mylibrary)


def show_ticket_info(mylibrary):
    st.subheader("Peak and off-peak pricings")
    off_peak_card, peak_card = st.columns(2)

    for card, period in [(off_peak_card, "Off-Peak"), (peak_card, "Peak")]:
        with card:
            with st.container(border=True):
                st.subheader(period)
                st.write(mylibrary.VISIT_PERIOD_LABELS[period])
                st.caption("Prices per person")
                adult_column, child_column = st.columns(2)
                adult_column.metric("Adult", f"${mylibrary.get_ticket_price('adult', period):.2f}")
                child_column.metric("Child", f"${mylibrary.get_ticket_price('child', period):.2f}")
    st.caption("Adults are aged 13 and above. Children are aged 12 and below. Public Holidays always use peak prices.")

    st.subheader("Ticket Pricing")
    price_rows = []
    for category, label in [("adult", "Adult"), ("child", "Child")]:
        for express in [False, True]:
            admission_label = "Standard"
            if express:
                admission_label = "Express"
            off_peak_price = mylibrary.get_ticket_price(category, "Off-Peak", express)
            peak_price = mylibrary.get_ticket_price(category, "Peak", express)
            price_rows.append({
                "Visitor": label,
                "Admission": admission_label,
                "Off-Peak": f"${off_peak_price:.2f}",
                "Peak": f"${peak_price:.2f}",
            })
    st.table(price_rows)
    st.caption("Express costs twice standard admission. Prices shown are before family savings.")

    tour_column, savings_column = st.columns(2)
    with tour_column:
        with st.container(border=True):
            st.subheader("Guides for your visit")
            st.write(f"**Audio guide rental** · ${mylibrary.TICKET_PRICES['audio_guide']:.2f} each")
            tour_rows = []
            for duration, price in mylibrary.TICKET_PRICES["tour"].items():
                if duration != "None":
                    tour_rows.append({"Guided tour": duration, "Per tour guide": f"${price:.2f}"})
            st.table(tour_rows)
            st.write(f"**Maximum {mylibrary.MAX_PEOPLE_PER_GUIDE} visitors per tour guide.** Additional guides are added automatically for larger groups.")
            st.caption("16 visitors need 2 guides. Audio guide and tour fees apply on all visit days.")

    with savings_column:
        with st.container(border=True):
            st.subheader("Family savings")
            st.write(f"**Save {mylibrary.TICKET_PRICES['family_discount']}% with family tickets**")
            st.markdown(
                "- **Group size** · At least 3 people, including at least 1 child.\n"
                f"- **Family rate** · Up to {mylibrary.MAX_ADULTS_PER_CHILD} adults per child. "
                "Additional adults pay standard admission."
            )
            st.markdown(
                "**How discounts are applied**\n\n"
                "Off-peak savings apply first, followed by eligible family savings. "
                "Audio guides and tours are charged separately."
            )


def clear_booking():
    visit_date = get_default_date()
    # Put the form back to its starting values.
    st.session_state.update(
        DEFAULT_BOOKING_VALUES,
        visit_date=visit_date,
        visit_calendar_year=visit_date.year,
        visit_calendar_month=visit_date.month,
    )
    st.session_state.pop("checkout_booking", None)


def save_booking_for_checkout(breakdown, ticket_type, guide_count):
    if st.session_state.visit_date < get_singapore_date():
        return
    # Save the choices so the user can go back and edit them.
    booking_choices = {}
    for key in BOOKING_FIELDS:
        booking_choices[key] = st.session_state[key]
    st.session_state.checkout_booking = {
        "selections": booking_choices,
        "breakdown": breakdown,
        "ticket_type": ticket_type,
        "guide_count": guide_count,
        "confirmed": False,
    }


def return_to_booking():
    booking = st.session_state.pop("checkout_booking")
    st.session_state.update(booking["selections"])


def confirm_payment():
    booking = st.session_state.checkout_booking
    visit_date = booking["selections"]["visit_date"]
    # The visit date might have passed while checkout was open.
    if visit_date >= get_singapore_date():
        booking["confirmed"] = True


def show_checkout():
    booking = st.session_state.checkout_booking
    booking_choices = booking["selections"]
    breakdown = booking["breakdown"]
    confirmed = booking.get("confirmed", False)
    date_has_passed = booking_choices["visit_date"] < get_singapore_date()

    if confirmed:
        st.subheader("Booking confirmation")
        st.success("Booking confirmed.")
        total_label = "Total payment"
    else:
        st.subheader("Checkout")
        total_label = "Total to pay"

    with st.container(border=True):
        st.write(f"**{booking['ticket_type']} admission**")
        st.write(booking_choices["visit_date"].strftime("%A, %d %B %Y"))
        express_adults = booking_choices["express_adults"]
        express_children = booking_choices["express_children"]
        line_items = [
            ("Adult tickets", str(booking_choices["adults"]), "Adult tickets"),
            ("Child tickets", str(booking_choices["children"]), "Child tickets"),
            ("Express upgrades", f"{express_adults} adult, {express_children} child", "Express upgrade"),
            ("Off-peak discount", "", "Off-peak discount"),
            ("Family discount", "", "Family discount"),
            ("Audio guides", str(booking_choices["rental"]), "Audio guides"),
            (f"{booking_choices['tour']} guided tour", f"{booking['guide_count']} guide(s)", "Group tour"),
        ]
        # Skip rows with a price of zero.
        rows = []
        for label, quantity, price_key in line_items:
            amount = breakdown[price_key]
            if amount:
                sign = ""
                if amount < 0:
                    sign = "-"
                rows.append({
                    "Item": label,
                    "Quantity": quantity,
                    "Amount (SGD)": f"{sign}${abs(amount):.2f}",
                })
        st.table(rows)
        st.metric(total_label, f"S${breakdown['Total to pay']:.2f}")

    if confirmed:
        st.button("Book more tickets", on_click=clear_booking)
    else:
        back_column, pay_column = st.columns(2)
        back_column.button("Back to booking", on_click=return_to_booking)
        pay_column.button(
            "Make payment", type="primary", on_click=confirm_payment,
            disabled=date_has_passed,
        )
        if date_has_passed:
            st.warning("This visit date has passed. Go back and choose today or a future date.")


def show_booking_form(mylibrary):
    choices_column, summary_column = st.columns([3, 2], gap="large")
    with choices_column:
        with st.container(border=True):
            with st.container(horizontal=True, horizontal_alignment="distribute"):
                st.subheader("Your visit")
                st.button("Reset", on_click=clear_booking)
            visit_date = show_visit_calendar()
            date_has_passed = visit_date < get_singapore_date()
            if date_has_passed:
                st.warning("Choose today or a future date to continue.")
            ticket_type = get_visit_period(visit_date)
            st.write(f"**{ticket_type} admission**")
            st.caption(mylibrary.VISIT_PERIOD_LABELS[ticket_type])
            adult_column, child_column = st.columns(2)
            adults = adult_column.number_input("Adults · ages 13+", min_value=0, step=1, key="adults")
            children = child_column.number_input("Children · ages 0–12", min_value=0, step=1, key="children")
            family = st.checkbox("Apply family savings", key="family")
            family_adults, extra_adults = mylibrary.count_family_adults(adults, children)

            if mylibrary.can_get_family_discount(adults, children):
                st.caption(f"Eligible for family savings on {family_adults} adult(s) and {children} child(ren). {extra_adults} additional adult(s) pay standard admission.")
            elif family:
                st.warning("Family tickets need at least 3 people, including at least 1 child.")
            else:
                st.caption("Family savings require 3 or more visitors, including at least 1 child.")

        with st.container(border=True):
            st.subheader("Express admission")
            st.caption("Choose how many tickets to upgrade. These are included in your visitor counts above.")
            # Lower the express count if the user removes some tickets.
            for key, maximum in [("express_adults", adults), ("express_children", children)]:
                st.session_state[key] = min(st.session_state.get(key, 0), maximum)
            adult_column, child_column = st.columns(2)
            express_adults = adult_column.number_input("Adult express tickets", min_value=0, max_value=adults, step=1, key="express_adults")
            express_children = child_column.number_input("Child express tickets", min_value=0, max_value=children, step=1, key="express_children")

        with st.container(border=True):
            st.subheader("Guides and extras")
            rental = st.number_input("Audio guides", min_value=0, step=1, key="rental")
            tour = st.selectbox("Guided tour", options=list(mylibrary.TICKET_PRICES["tour"]), key="tour")
            people = adults + children
            guide_count = 0

            if tour != "None":
                guide_count = mylibrary.count_tour_guides(people)
                st.caption(f"{guide_count} tour guide(s) for {people} visitors · ${mylibrary.TICKET_PRICES['tour'][tour]:.2f} per guide · maximum {mylibrary.MAX_PEOPLE_PER_GUIDE} visitors per guide.")

    with summary_column:
        with st.container(border=True):
            st.subheader("Your booking")
            st.caption("Updates automatically as you change your selections.")
            st.write(f"**{ticket_type} admission**")
            st.write(visit_date.strftime("%A, %d %B %Y"))
            st.write(f"{adults} adult(s) · {children} child(ren)")
            st.write(f"Express upgrades · {express_adults} adult(s), {express_children} child(ren)")

            if family and extra_adults:
                st.caption(f"Family rate covers {family_adults} adult(s) and {children} child(ren). {extra_adults} adult(s) pay standard admission.")
            st.write(f"Audio guides · {rental}")

            if tour != "None":
                st.write(f"{tour} tour · {guide_count} guide(s)")
            st.divider()

            # Show $0.00 until the user adds a ticket.
            if people == 0:
                st.metric("Total to pay", "$0.00")
                st.info("Add your tickets to see a price breakdown.")

            else:
                try:
                    result = mylibrary.get_booking_costs(
                        adults=adults, children=children, rental=rental, ticket_type=ticket_type,
                        family=family, tour=tour,
                        express_adults=express_adults, express_children=express_children,
                    )
                except ValueError as error:
                    st.error(str(error))

                else:
                    st.metric("Total to pay", f"${result['Total to pay']:.2f}")
                    for item in ["Basic ticket total", "Express upgrade", "Off-peak discount", "Family discount", "Audio guides", "Group tour"]:
                        amount = result[item]
                        if amount != 0:
                            label_column, amount_column = st.columns([3, 1])
                            label_column.write(item)
                            if amount < 0:
                                amount_column.write(f"-${abs(amount):.2f}")
                            else:
                                amount_column.write(f"${amount:.2f}")
                    with st.expander("Full price breakdown"):
                        breakdown_rows = []
                        for item, amount in result.items():
                            breakdown_rows.append({"Item": item, "Amount": f"${amount:.2f}"})
                        st.table(breakdown_rows)
                    st.button(
                        "Continue to checkout", type="primary", on_click=save_booking_for_checkout,
                        args=(result, ticket_type, guide_count),
                        disabled=date_has_passed,
                    )
