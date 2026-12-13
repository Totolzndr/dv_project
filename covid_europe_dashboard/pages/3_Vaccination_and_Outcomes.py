import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_project_data


data = load_project_data()
scope = st.session_state.scope
highlighted = st.session_state.highlighted
colors = st.session_state.colors

monthly = data["monthly"]

INDICATORS = {
    "stringency": "Stringency Index",
    "fully_vaccinated": "Fully vaccinated population (%)",
    "cases_per_100k": "New cases per 100k",
    "deaths_per_100k": "New deaths per 100k",
}


st.title("3. Vaccination, Restrictions and Outcomes")

st.markdown("""
How did restrictions, cases and deaths change as vaccination coverage increased?
The black line is the monthly median of the selected countries.
""")

median = (
    monthly[monthly["code"].isin(scope)]
    .groupby("month", as_index=False)[list(INDICATORS)]
    .median()
)

if median["stringency"].isna().all():
    st.warning("No restriction data for the selected countries.")
    st.stop()

col1, col2 = st.columns(2)
col1.metric(
    f"Highest stringency ({median.loc[median['stringency'].idxmax(), 'month']:%b %Y})",
    f"{median['stringency'].max():.0f} / 100",
    border=True
)
col2.metric(
    "Fully vaccinated by Dec 2022",
    f"{median['fully_vaccinated'].iloc[-1]:.0f}%",
    border=True
)

st.divider()


# One chart per indicator

chart_data = pd.concat([
    median.assign(country="Median"),
    monthly[monthly["code"].isin(highlighted)],
])

columns = st.columns(2)

for i, (column, title) in enumerate(INDICATORS.items()):
    fig = px.line(
        chart_data,
        x="month",
        y=column,
        color="country",
        color_discrete_map=colors,
        title=title,
        labels={"month": "Month", column: title, "country": "Country"}
    )
    fig.update_traces(line_width=3, selector={"name": "Median"})
    # Taller chart, legend below it so it does not cover the top of the lines
    fig.update_layout(height=550, legend={"orientation": "h", "y": -0.2, "yanchor": "top", "title": ""})
    columns[i % 2].plotly_chart(fig, width="stretch")

st.divider()


# Monthly data

st.header("Monthly median of the selected countries")

table = median.rename(columns={"month": "Month", **INDICATORS})
table["Month"] = table["Month"].dt.strftime("%Y-%m")

st.dataframe(table.round(2), width="stretch", hide_index=True)

st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
These trends show associations, not causal relationships.
""")
