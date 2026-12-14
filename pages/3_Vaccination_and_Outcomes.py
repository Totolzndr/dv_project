import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_project_data


# --------------------------------------------------
# 1. Load data and retrieve shared variables
# --------------------------------------------------

# Load the project dataset.
data = load_project_data()

# Retrieve the countries selected in the sidebar and their colours.
scope = st.session_state.scope
highlighted = st.session_state.highlighted
colors = st.session_state.colors

# Retrieve the monthly dataset.
monthly = data["monthly"]


# Define the indicators and their corresponding dashboard titles.
INDICATORS = {
    "stringency": "Stringency Index",
    "fully_vaccinated": "Fully vaccinated population (%)",
    "cases_per_100k": "New cases per 100k",
    "deaths_per_100k": "New deaths per 100k",
}


# --------------------------------------------------
# 2. Page introduction and data preparation
# --------------------------------------------------

st.title("3. Vaccination, Restrictions and Outcomes")

st.markdown("""
How did restrictions, cases and deaths change as vaccination coverage increased?
The black line is the monthly median of the selected countries.
""")

# Keep only the countries included in the analysis.
# Calculate the monthly median for each indicator across selected countries.
median = (
    monthly[monthly["code"].isin(scope)]
    .groupby("month", as_index=False)[list(INDICATORS)]
    .median()
)

# Stop the page if no restriction data is available.
if median["stringency"].isna().all():
    st.warning("No restriction data for the selected countries.")
    st.stop()


# --------------------------------------------------
# 3. Display summary metrics
# --------------------------------------------------

# Create two columns to display the key indicators.
col1, col2 = st.columns(2)

# Find the month with the highest median Stringency Index.
col1.metric(
    f"Highest stringency ({median.loc[median['stringency'].idxmax(), 'month']:%b %Y})",
    f"{median['stringency'].max():.0f} / 100",
    border=True
)

# Display the latest available monthly median vaccination percentage.
col2.metric(
    "Fully vaccinated by Dec 2022",
    f"{median['fully_vaccinated'].iloc[-1]:.0f}%",
    border=True
)

st.divider()


# --------------------------------------------------
# 4. Prepare data for the charts
# --------------------------------------------------

# Combine the monthly median with the individual data
# of the highlighted countries.
# The median is identified as a separate series called "Median".
chart_data = pd.concat([
    median.assign(country="Median"),
    monthly[monthly["code"].isin(highlighted)],
])


# --------------------------------------------------
# 5. Create the four line charts
# --------------------------------------------------

# Create two columns to arrange the charts in a 2x2 layout.
columns = st.columns(2)

# Generate one line chart for each indicator.
for i, (column, title) in enumerate(INDICATORS.items()):

    # Create an interactive line chart showing monthly changes.
    # Each country is represented by a different colour.
    fig = px.line(
        chart_data,
        x="month",
        y=column,
        color="country",
        color_discrete_map=colors,
        title=title,
        labels={"month": "Month", column: title, "country": "Country"}
    )

    # Make the median line thicker than individual country lines.
    fig.update_traces(line_width=3, selector={"name": "Median"})

    # Increase chart height and place the horizontal legend below the chart.
    fig.update_layout(
        height=550,
        legend={
            "orientation": "h",
            "y": -0.2,
            "yanchor": "top",
            "title": ""
        }
    )

    # Alternate charts between the two columns.
    columns[i % 2].plotly_chart(fig, width="stretch")


st.divider()


# --------------------------------------------------
# 6. Display monthly median data
# --------------------------------------------------

st.header("Monthly median of the selected countries")

# Rename the columns to make the table easier to read.
table = median.rename(columns={"month": "Month", **INDICATORS})

# Format dates as YYYY-MM.
table["Month"] = table["Month"].dt.strftime("%Y-%m")

# Display the monthly median values rounded to two decimal places.
st.dataframe(
    table.round(2),
    width="stretch",
    hide_index=True
)


# --------------------------------------------------
# 7. Display data sources and interpretation warning
# --------------------------------------------------

# Display the data sources and clarify that observed associations
# do not necessarily imply causal relationships.
st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
These trends show associations, not causal relationships.
""")