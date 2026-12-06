import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from streamlit_autorefresh import st_autorefresh
from utils.data_loader import load_project_data


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="COVID-19 in Europe",
    page_icon="🌍",
    layout="wide"
)


# ============================================================
# LOAD DATA
# ============================================================

data = load_project_data()

owid = data["owid"]
day0 = data["day0"]


# ============================================================
# PROJECT OVERVIEW
# ============================================================

st.title("COVID-19 in Europe")
st.subheader("Government interventions, mortality and vaccination")

st.markdown("""
## Project overview

This project explores the evolution of the COVID-19 pandemic across European
countries between 2020 and 2022.

It focuses on three main research questions:

1. **Interventions and cases:** How did COVID-19 case trajectories change
   following major government interventions?

2. **Intervention timing and mortality:** Were countries that introduced
   interventions at lower case levels associated with lower excess mortality?

3. **Vaccination and outcomes:** How did restrictions, vaccination coverage
   and epidemiological outcomes evolve together?

The dashboard is based on data from Our World in Data (OWID) and the
Oxford COVID-19 Government Response Tracker (OxCGRT).
""")


# ============================================================
# EUROPE MAP
# ============================================================

st.divider()

st.header("COVID-19 across Europe")

st.write(
    "Explore how the pandemic and government responses differed "
    "between European countries over time."
)


# ------------------------------------------------------------
# PLAY / PAUSE
# ------------------------------------------------------------

if "selected_date" not in st.session_state:
    st.session_state.selected_date = date(2020, 1, 1)

if "playing" not in st.session_state:
    st.session_state.playing = False

if st.session_state.playing:

    next_date = (
        pd.Timestamp(st.session_state.selected_date)
        + pd.DateOffset(months=1)
    )

    max_date = pd.Timestamp(date(2022, 12, 31))

    if next_date >= max_date:
        st.session_state.selected_date = date(2022, 12, 31)
        st.session_state.playing = False
    else:
        st.session_state.selected_date = next_date.date()


# ------------------------------------------------------------
# DATE FILTER
# ------------------------------------------------------------

st.subheader("Choose a date")

col1, col2 = st.columns([1, 5])

with col1:
    if st.button("⏸ Pause" if st.session_state.playing else "▶ Play"):
        st.session_state.playing = not st.session_state.playing

with col2:
    st.caption("The animation advances one month at a time.")

selected_date = st.slider(
    "Select a date",
    min_value=date(2020, 1, 1),
    max_value=date(2022, 12, 31),
    key="selected_date",
    format="DD/MM/YYYY"
)

selected_date = pd.Timestamp(selected_date)

if st.session_state.playing:
    st_autorefresh(
        interval=700,
        key="map_refresh"
    )

# ------------------------------------------------------------
# INDICATOR SELECTOR
# ------------------------------------------------------------

indicator = st.selectbox(
    "Choose an indicator:",
    [
        "First intervention date",
        "Cumulative excess mortality",
        "Fully vaccinated population"
    ]
)


# ------------------------------------------------------------
# PREPARE MAP DATA
# ------------------------------------------------------------

if indicator == "First intervention date":

    map_data = day0[
        ["CountryName", "CountryCode", "day0"]
    ].copy()

    map_data["day0"] = pd.to_datetime(map_data["day0"])

    map_data = map_data[
    map_data["day0"] <= selected_date
    ]

    map_data["value"] = (
        map_data["day0"] - pd.Timestamp("2020-01-01")
    ).dt.days

    map_data["intervention_date"] = (
        map_data["day0"].dt.strftime("%Y-%m-%d")
    )

    color_title = "Days since Jan 1, 2020"
    hover_columns = ["intervention_date"]

    map_title = "Date of first major intervention"


elif indicator == "Cumulative excess mortality":

    mortality = owid[
        [
            "country",
            "code",
            "date",
            "excess_mortality_cumulative_per_million"
        ]
    ].copy()

    mortality["date"] = pd.to_datetime(mortality["date"])

    mortality = mortality[
    mortality["date"] <= selected_date
    ]

    mortality = mortality.dropna(
        subset=["excess_mortality_cumulative_per_million"]
    )

    mortality = mortality.sort_values("date")

    mortality = mortality.groupby(
        "code",
        as_index=False
    ).tail(1)

    map_data = mortality[
        [
            "country",
            "code",
            "date",
            "excess_mortality_cumulative_per_million"
        ]
    ].copy()

    map_data = map_data.rename(
        columns={
            "country": "CountryName",
            "code": "CountryCode"
        }
    )

    map_data["value"] = (
        map_data["excess_mortality_cumulative_per_million"]
    )

    map_data["observation_date"] = (
        map_data["date"].dt.strftime("%Y-%m-%d")
    )

    color_title = "Excess deaths per million"
    hover_columns = ["observation_date"]

    map_title = "Cumulative excess mortality"


else:

    vaccination = owid[
        [
            "country",
            "code",
            "date",
            "people_fully_vaccinated_per_hundred"
        ]
    ].copy()

    vaccination["date"] = pd.to_datetime(vaccination["date"])

    vaccination = vaccination[
        vaccination["date"] <= selected_date
    ]

    vaccination = vaccination.dropna(
        subset=["people_fully_vaccinated_per_hundred"]
    )

    vaccination = vaccination.sort_values("date")

    vaccination = vaccination.groupby(
        "code",
        as_index=False
    ).tail(1)

    map_data = vaccination[
        [
            "country",
            "code",
            "date",
            "people_fully_vaccinated_per_hundred"
        ]
    ].copy()

    map_data = map_data.rename(
        columns={
            "country": "CountryName",
            "code": "CountryCode"
        }
    )

    map_data["value"] = (
        map_data["people_fully_vaccinated_per_hundred"]
    )

    map_data["vaccination_date"] = (
        map_data["date"].dt.strftime("%Y-%m-%d")
    )

    color_title = "Fully vaccinated (%)"
    hover_columns = ["vaccination_date"]

    map_title = "Fully vaccinated population"


# ------------------------------------------------------------
# DISPLAY MAP
# ------------------------------------------------------------

map_data = map_data.dropna(
    subset=["CountryCode", "value"]
)

if map_data.empty:

    st.warning(
        "No data available for this indicator and time period. "
        "Try selecting a different date range."
    )

else:

    fig = px.choropleth(
        map_data,
        locations="CountryCode",
        locationmode="ISO-3",
        color="value",
        hover_name="CountryName",
        hover_data=hover_columns,
        color_continuous_scale="Viridis",
        projection="natural earth",
        title=map_title,
        labels={
            "value": color_title,
            "intervention_date": "First intervention",
            "vaccination_date": "Observation date",
            "observation_date": "Observation date"
        }
    )

    fig.update_geos(
        scope="europe",
        showcountries=True,
        showcoastlines=True,
        showland=True
    )

    fig.update_layout(
        height=600,
        margin={"r": 0, "t": 50, "l": 0, "b": 0}
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        f"Countries displayed: {map_data['CountryCode'].nunique()}. "
        "Hover over a country to see its value."
    )


# ------------------------------------------------------------
# MAP EXPLANATION
# ------------------------------------------------------------

if indicator == "First intervention date":

    st.caption(
        "The map shows the date of the first recorded major stay-at-home "
        "requirement within the selected period."
    )

elif indicator == "Cumulative excess mortality":

    st.caption(
        "For each country, the map displays the latest available "
        "cumulative excess mortality value within the selected period."
    )

else:

    st.caption(
        "For each country, the map displays the latest available "
        "percentage of fully vaccinated people within the selected period."
    )


# ============================================================
# RESEARCH QUESTIONS
# ============================================================

st.divider()

st.header("Research questions")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 1. Interventions and cases")
    st.write("""
    Explore how COVID-19 cases evolved before and after the introduction
    of major stay-at-home requirements.
    """)

with col2:
    st.markdown("### 2. Intervention and mortality")
    st.write("""
    Investigate the association between the number of cases at the time
    of intervention and cumulative excess mortality.
    """)

with col3:
    st.markdown("### 3. Vaccination and outcomes")
    st.write("""
    Examine the evolution of government restrictions, vaccination coverage,
    cases and deaths over time.
    """)

st.info(
    "Use the pages in the sidebar to explore each research question "
    "and its visualizations."
)


# ============================================================
# DATA SOURCES
# ============================================================

st.divider()

st.header("Data sources")

st.markdown("""
- **Our World in Data (OWID):** COVID-19 cases, deaths, excess mortality,
  vaccination and population data.
- **Oxford COVID-19 Government Response Tracker (OxCGRT):**
  government policies and restrictions.

The analysis focuses on European countries over the period
**January 2020 – December 2022**.
""")

st.caption("""
This project is descriptive and exploratory. The visualizations show
associations and temporal patterns, not causal relationships.
""")