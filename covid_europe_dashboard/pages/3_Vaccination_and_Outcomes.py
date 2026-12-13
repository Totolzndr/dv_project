import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_project_data


# Load the project data and shared filters from the main app
data = load_project_data()
scope = st.session_state.scope
highlighted = st.session_state.highlighted
colors = st.session_state.colors

# Monthly dataset
monthly = data["monthly"]


# Map each dataframe column to the title displayed in the dashboard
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


# Calculate the monthly median for the countries included in the analysis
median = (
    monthly[monthly["code"].isin(scope)]
    .groupby("month", as_index=False)[list(INDICATORS)]
    .median()
)


# Stop if there is no restriction data to display
if median["stringency"].isna().all():
    st.warning("No restriction data for the selected countries.")
    st.stop()


# Display two summary metrics
col1, col2 = st.columns(2)

# Find the month with the highest median Stringency Index
col1.metric(
    f"Highest stringency ({median.loc[median['stringency'].idxmax(), 'month']:%b %Y})",
    f"{median['stringency'].max():.0f} / 100",
    border=True
)

# Display the last available monthly median vaccination percentage
col2.metric(
    "Fully vaccinated by Dec 2022",
    f"{median['fully_vaccinated'].iloc[-1]:.0f}%",
    border=True
)

st.divider()


# Combine the median series with the individual highlighted countries
chart_data = pd.concat([
    median.assign(country="Median"),
    monthly[monthly["code"].isin(highlighted)],
])


# Create two columns to display the four charts in a 2x2 layout
columns = st.columns(2)


# Generate one line chart for each indicator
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

    # Make the median line thicker than the individual country lines
    fig.update_traces(line_width=3, selector={"name": "Median"})

    # Increase chart height and place the legend below the chart
    fig.update_layout(
        height=550,
        legend={
            "orientation": "h",
            "y": -0.2,
            "yanchor": "top",
            "title": ""
        }
    )

    # Alternate between the two columns
    columns[i % 2].plotly_chart(fig, width="stretch")


st.divider()


# Display the monthly median values in a table
st.header("Monthly median of the selected countries")

# Rename the columns to make the table easier to read
table = median.rename(columns={"month": "Month", **INDICATORS})

# Format dates as YYYY-MM
table["Month"] = table["Month"].dt.strftime("%Y-%m")

st.dataframe(
    table.round(2),
    width="stretch",
    hide_index=True
)


# Display the data sources and interpretation warning
st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
These trends show associations, not causal relationships.
""")