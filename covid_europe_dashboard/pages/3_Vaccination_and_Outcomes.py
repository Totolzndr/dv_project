import streamlit as st
import plotly.express as px

from utils.data_loader import load_project_data


st.set_page_config(
    page_title="Vaccination and Outcomes",
    page_icon="💉",
    layout="wide"
)

data = load_project_data()
q3 = data["q3"]


st.title("3. Vaccination, Restrictions and COVID-19 Outcomes")

st.markdown("""
This page explores how government restrictions, vaccination coverage
and epidemiological outcomes evolved together across European countries
between 2020 and 2022.

The charts show monthly European median values.
""")

st.divider()


# --------------------------------------------------
# 1. Stringency Index
# --------------------------------------------------

st.header("Government restrictions")

fig1 = px.line(
    q3,
    x="month",
    y="StringencyIndex_Average",
    labels={
        "month": "Month",
        "StringencyIndex_Average": "Stringency Index"
    },
    title="Evolution of government restrictions"
)

st.plotly_chart(fig1, use_container_width=True)


# --------------------------------------------------
# 2. Vaccination
# --------------------------------------------------

st.header("Vaccination coverage")

fig2 = px.line(
    q3,
    x="month",
    y="people_fully_vaccinated_per_hundred",
    labels={
        "month": "Month",
        "people_fully_vaccinated_per_hundred":
            "Fully vaccinated population (%)"
    },
    title="Evolution of full vaccination coverage"
)

st.plotly_chart(fig2, use_container_width=True)


# --------------------------------------------------
# 3. COVID-19 cases
# --------------------------------------------------

st.header("COVID-19 cases")

fig3 = px.line(
    q3,
    x="month",
    y="new_cases_smoothed_per_million",
    labels={
        "month": "Month",
        "new_cases_smoothed_per_million":
            "New cases per million"
    },
    title="Evolution of new COVID-19 cases"
)

st.plotly_chart(fig3, use_container_width=True)


# --------------------------------------------------
# 4. COVID-19 deaths
# --------------------------------------------------

st.header("COVID-19 deaths")

fig4 = px.line(
    q3,
    x="month",
    y="new_deaths_smoothed_per_million",
    labels={
        "month": "Month",
        "new_deaths_smoothed_per_million":
            "New deaths per million"
    },
    title="Evolution of new COVID-19 deaths"
)

st.plotly_chart(fig4, use_container_width=True)


st.divider()


# --------------------------------------------------
# 5. Monthly data
# --------------------------------------------------

st.header("Monthly European indicators")

display_data = q3.rename(columns={
    "month": "Month",
    "StringencyIndex_Average": "Stringency Index",
    "people_fully_vaccinated_per_hundred":
        "Fully vaccinated population (%)",
    "new_cases_smoothed_per_million": "New cases per million",
    "new_deaths_smoothed_per_million": "New deaths per million"
})

st.dataframe(
    display_data,
    use_container_width=True,
    hide_index=True
)


st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
Values represent monthly medians across European countries.
These trends show associations, not causal relationships.
""")