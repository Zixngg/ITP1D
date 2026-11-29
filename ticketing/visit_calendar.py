"""
Group 13
Wang Zixing (1011872)
Tan Zi Ning (1011991)
Ng Jun Hao (1011764)
"""
import calendar
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

DATE_FORMAT = "%A, %d %B %Y"

# This list includes replacement holidays.
HOLIDAYS_BY_YEAR = {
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


def get_visit_period(visit_date):
    if visit_date.year not in HOLIDAYS_BY_YEAR:
        raise ValueError("Public holiday dates have not been configured for this year.")
    is_holiday = visit_date.isoformat() in HOLIDAYS_BY_YEAR[visit_date.year]
    # Monday is 0, so Friday starts at 4.
    if visit_date.weekday() >= 4 or is_holiday:
        return "Peak"
    return "Off-Peak"


def save_visit_date(selected_date):
    if selected_date >= get_singapore_date():
        st.session_state.visit_date = selected_date


def get_singapore_date():
    singapore_timezone = timezone(timedelta(hours=8))
    return datetime.now(singapore_timezone).date()


def get_default_date():
    today = get_singapore_date()
    # Only use years in the holiday list.
    if today.year in HOLIDAYS_BY_YEAR:
        return today
    first_year = min(HOLIDAYS_BY_YEAR)
    return date(first_year, 1, 1)


def get_month_name(month):
    return calendar.month_name[month]


def show_visit_calendar():
    today = get_singapore_date()
    if "visit_date" not in st.session_state:
        st.session_state.visit_date = get_default_date()
    selected = st.session_state.visit_date
    # Browsing another month keeps the chosen date.
    st.session_state.setdefault("visit_calendar_year", selected.year)
    st.session_state.setdefault("visit_calendar_month", selected.month)

    css_file = Path(__file__).with_name("visit_calendar.css")
    styles = css_file.read_text(encoding="utf-8")
    st.markdown(f"<style>{styles}</style>", unsafe_allow_html=True)

    st.write("Visit date")
    with st.popover(selected.strftime(DATE_FORMAT), use_container_width=True):
        st.markdown("**Choose your visit date**")
        year_column, month_column = st.columns([1, 2])
        year = year_column.selectbox("Year", sorted(HOLIDAYS_BY_YEAR),
                                     key="visit_calendar_year")
        month = month_column.selectbox("Month", list(range(1, 13)),
                                      format_func=get_month_name, key="visit_calendar_month")
        # Show what each calendar colour means.
        st.markdown(
            '<div class="visit-legend">\n'
            '        <span><i class="visit-dot off-peak"></i>Off-peak</span>\n'
            '        <span><i class="visit-dot peak"></i>Peak</span>\n'
            '        <span><i class="visit-dot selected"></i>Selected</span>\n'
            '        </div>',
            unsafe_allow_html=True,
        )

        columns = st.columns(7)
        for i in range(7):
            columns[i].markdown(f"**{calendar.day_abbr[i]}**")

        for week in calendar.monthcalendar(year, month):
            columns = st.columns(7)
            for i in range(7):
                column = columns[i]
                day_number = week[i]
                # A zero is a blank spot in the calendar.
                if day_number == 0:
                    column.write("")
                    continue
                day = date(year, month, day_number)
                date_text = day.isoformat()
                period = get_visit_period(day)
                colour_key = "offpeak"
                if period == "Peak":
                    colour_key = "peak"
                # The button key tells the CSS which colour and outline to use.
                button_key = f"visit_day_{colour_key}_{date_text}"
                if day == selected:
                    button_key += "_selected"
                label = f"{day.strftime(DATE_FORMAT)} · {period}"
                if date_text in HOLIDAYS_BY_YEAR[year]:
                    label += " · Public Holiday"
                column.button(
                    str(day_number), key=button_key, help=label,
                    disabled=day < today,
                    on_click=save_visit_date, args=(day,),
                )
        st.caption("You can book for today or a future date.")
        st.caption("Off-peak · Monday–Thursday. Peak · Friday–Sunday and Singapore Public Holidays.")
        st.caption("Holiday calendar available for 2026–2027.")
    return selected
