import calendar
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

DATE_FORMAT = "%A, %d %B %Y"

# Include substitute Mondays when a public holiday falls on Sunday.
PUBLIC_HOLIDAYS = {
    2026: {
        "2026-01-01", "2026-02-17", "2026-02-18", "2026-03-21",
        "2026-04-03", "2026-05-01", "2026-05-27", "2026-05-31",
        "2026-06-01", "2026-08-09", "2026-08-10", "2026-11-08",
        "2026-11-09", "2026-12-25",
    },
    2027: {
        "2027-01-01", "2027-02-06", "2027-02-07", "2027-02-08",
        "2027-03-10", "2027-03-26", "2027-05-01", "2027-05-17",
        "2027-05-20", "2027-08-09", "2027-10-28", "2027-12-25",
    },
}


def visit_period(visit_date):
    if visit_date.year not in PUBLIC_HOLIDAYS:
        raise ValueError("Public holiday dates have not been configured for this year.")
    is_holiday = visit_date.isoformat() in PUBLIC_HOLIDAYS[visit_date.year]
    # Python counts Monday as 0, so Friday through Sunday are 4 through 6.
    if visit_date.weekday() >= 4 or is_holiday:
        return "Peak"
    return "Off-Peak"


def _select_day(selected_date):
    if selected_date >= singapore_today():
        st.session_state.visit_date = selected_date


def singapore_today():
    singapore_timezone = timezone(timedelta(hours=8))
    return datetime.now(singapore_timezone).date()


def default_visit_date():
    today = singapore_today()
    # Limit available years to those with verified holiday data.
    if today.year in PUBLIC_HOLIDAYS:
        return today
    first_year = min(PUBLIC_HOLIDAYS)
    return date(first_year, 1, 1)


def month_name(month):
    return calendar.month_name[month]


def visit_calendar():
    today = singapore_today()
    if "visit_date" not in st.session_state:
        st.session_state.visit_date = default_visit_date()
    selected = st.session_state.visit_date
    # Keep the month being viewed separate from the date picked for the booking.
    st.session_state.setdefault("visit_calendar_year", selected.year)
    st.session_state.setdefault("visit_calendar_month", selected.month)

    css_file = Path(__file__).with_name("visit_calendar.css")
    styles = css_file.read_text(encoding="utf-8")
    st.markdown(f"<style>{styles}</style>", unsafe_allow_html=True)

    st.write("Visit date")
    with st.popover(selected.strftime(DATE_FORMAT), use_container_width=True):
        st.markdown("**Choose your visit date**")
        year_column, month_column = st.columns([1, 2])
        year = year_column.selectbox("Year", sorted(PUBLIC_HOLIDAYS),
                                     key="visit_calendar_year")
        month = month_column.selectbox("Month", list(range(1, 13)),
                                      format_func=month_name, key="visit_calendar_month")
        st.markdown('''<div class="visit-legend">
        <span><i class="visit-dot off-peak"></i>Off-peak</span>
        <span><i class="visit-dot peak"></i>Peak</span>
        <span><i class="visit-dot selected"></i>Selected</span>
        </div>''', unsafe_allow_html=True)

        columns = st.columns(7)
        for i in range(7):
            columns[i].markdown(f"**{calendar.day_abbr[i]}**")

        for week in calendar.monthcalendar(year, month):
            columns = st.columns(7)
            for i in range(7):
                column = columns[i]
                day_number = week[i]
                # A zero means this calendar cell is outside the current month.
                if day_number == 0:
                    column.write("")
                    continue
                day = date(year, month, day_number)
                date_text = day.isoformat()
                period = visit_period(day)
                colour_key = "offpeak"
                if period == "Peak":
                    colour_key = "peak"
                # The CSS uses the button key to set the colour and selected outline.
                button_key = f"visit_day_{colour_key}_{date_text}"
                if day == selected:
                    button_key += "_selected"
                label = f"{day.strftime(DATE_FORMAT)} · {period}"
                if date_text in PUBLIC_HOLIDAYS[year]:
                    label += " · Public Holiday"
                column.button(
                    str(day_number), key=button_key, help=label,
                    disabled=day < today,
                    on_click=_select_day, args=(day,),
                )
        st.caption("You can book for today or a future date.")
        st.caption("Off-peak · Monday–Thursday. Peak · Friday–Sunday and Singapore Public Holidays.")
        st.caption("Holiday calendar available for 2026–2027.")
    return selected
