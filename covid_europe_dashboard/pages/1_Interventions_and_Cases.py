import streamlit as st
import plotly.express as px

from utils.data_loader import load_project_data


st.set_page_config(
    page_title="Interventions and Cases",
    page_icon="📊",
    layout="wide"
)

data = load_project_data()

q1 = data["q1"]
day0 = data["day0"]


st.title("1. Government Interventions and COVID-19 Cases")

st.markdown("""
This page investigates how COVID-19 case trajectories changed
following the introduction of major stay-at-home requirements.

Day 0 represents the first recorded date on which a country
introduced a major stay-at-home requirement.
""")

st.divider()


# --------------------------------------------------
# 1. Key indicators
# --------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "Countries included",
        day0["CountryCode"].nunique()
    )

with col2:
    st.metric(
        "Observation window",
        "30 days before / 60 days after"
    )


st.divider()


# --------------------------------------------------
# 2. Country selection
# --------------------------------------------------

st.header("COVID-19 cases around the intervention")

countries = sorted(q1["CountryName"].dropna().unique())

selected_countries = st.multiselect(
    "Select countries to compare",
    countries,
    default=countries[:5]
)

filtered_q1 = q1[
    q1["CountryName"].isin(selected_countries)
]


# --------------------------------------------------
# 3. Cases evolution
# --------------------------------------------------

if not filtered_q1.empty:

    fig = px.line(
        filtered_q1,
        x="days_from_intervention",
        y="new_cases_smoothed_per_million",
        color="CountryName",
        labels={
            "days_from_intervention": "Days from intervention",
            "new_cases_smoothed_per_million": "New cases per million",
            "CountryName": "Country"
        },
        title="COVID-19 cases before and after the intervention"
    )

    fig.add_vline(
        x=0,
        line_dash="dash",
        line_color="red",
        annotation_text="Intervention (Day 0)"
    )

    fig.update_layout(
        hovermode="x unified",
        xaxis_title="Days relative to intervention",
        yaxis_title="New cases per million inhabitants"
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.warning("Select at least one country to display the chart.")


st.divider()


# --------------------------------------------------
# 4. Intervention dates
# --------------------------------------------------

st.header("First major intervention by country")

intervention_table = day0[
    ["CountryName", "day0"]
].copy()

intervention_table["day0"] = (
    intervention_table["day0"].dt.strftime("%Y-%m-%d")
)

intervention_table = intervention_table.sort_values("CountryName")

st.dataframe(
    intervention_table,
    use_container_width=True,
    hide_index=True
)


st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
The chart shows temporal associations and does not establish causality.
""")