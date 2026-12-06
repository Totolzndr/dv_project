import streamlit as st
import plotly.express as px
from scipy.stats import spearmanr

from utils.data_loader import load_project_data


st.set_page_config(
    page_title="Intervention and Mortality",
    page_icon="📉",
    layout="wide"
)

data = load_project_data()
q2 = data["q2"]


st.title("2. Intervention Timing and Excess Mortality")

st.markdown("""
This page investigates whether countries that introduced major
stay-at-home interventions at lower COVID-19 case levels were
associated with lower cumulative excess mortality.

For each country, we compare:
- New cases per million inhabitants on Day 0.
- Cumulative excess mortality per million inhabitants
  by 30 June 2020.
""")

st.divider()


# --------------------------------------------------
# 1. Key indicators
# --------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "Countries included",
        q2["CountryCode"].nunique()
    )

with col2:
    correlation, p_value = spearmanr(
        q2["new_cases_smoothed_per_million"],
        q2["excess_mortality_cumulative_per_million"]
    )

    st.metric(
        "Spearman correlation",
        f"{correlation:.2f}"
    )


st.divider()


# --------------------------------------------------
# 2. Scatter plot
# --------------------------------------------------

st.header("Intervention timing and excess mortality")

fig = px.scatter(
    q2,
    x="new_cases_smoothed_per_million",
    y="excess_mortality_cumulative_per_million",
    hover_name="CountryName",
    labels={
        "new_cases_smoothed_per_million":
            "New cases per million on Day 0",
        "excess_mortality_cumulative_per_million":
            "Cumulative excess mortality per million",
    },
    title="COVID-19 cases at intervention vs excess mortality",
    trendline="ols"
)

fig.update_layout(
    xaxis_title="New cases per million inhabitants on Day 0",
    yaxis_title="Cumulative excess mortality per million inhabitants"
)

st.plotly_chart(fig, use_container_width=True)


st.divider()


# --------------------------------------------------
# 3. Country data
# --------------------------------------------------

st.header("Country-level data")

display_data = q2[
    [
        "CountryName",
        "day0",
        "new_cases_smoothed_per_million",
        "excess_mortality_cumulative_per_million"
    ]
].copy()

display_data["day0"] = display_data["day0"].dt.strftime("%Y-%m-%d")

display_data = display_data.rename(columns={
    "CountryName": "Country",
    "day0": "Intervention date",
    "new_cases_smoothed_per_million": "New cases per million",
    "excess_mortality_cumulative_per_million":
        "Cumulative excess mortality per million"
})

st.dataframe(
    display_data,
    use_container_width=True,
    hide_index=True
)


st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
Correlation does not imply causation.
""")