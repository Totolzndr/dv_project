import plotly.express as px
import streamlit as st

from utils.data_loader import load_project_data


# --------------------------------------------------
# 1. Load data and retrieve shared variables
# --------------------------------------------------

data = load_project_data()

# Retrieve the countries selected in the sidebar.
scope = st.session_state.scope
highlighted = st.session_state.highlighted

# Keep only the selected countries in the Q2 dataset.
q2 = data["q2"][data["q2"]["code"].isin(scope)].copy()


# --------------------------------------------------
# 2. Page introduction and validation
# --------------------------------------------------

st.title("2. Intervention Timing and Excess Mortality")

st.markdown("""
Were countries that introduced a stay-at-home requirement at lower case levels
associated with lower excess mortality? Each dot is a country with a Day 0;
excess mortality is measured up to 30 June 2020.
""")

# Stop the page if fewer than two countries are available.
if len(q2) < 2:
    st.warning("Select at least two countries with a stay-at-home order before July 2020.")
    st.stop()


# --------------------------------------------------
# 3. Divide countries into two groups
# --------------------------------------------------

# Calculate the median case rate on Day 0.
# Countries below or equal to the median belong to the lower group.
lower = q2["cases_on_day0"] <= q2["cases_on_day0"].median()

# Display three summary metrics.
col1, col2, col3 = st.columns(3)

col1.metric("Countries included", len(q2), border=True)

# Median excess mortality for countries with lower case levels.
col2.metric(
    "Median excess deaths per million, lower case level on Day 0",
    f"{q2.loc[lower, 'excess_mortality'].median():,.0f}",
    border=True
)

# Median excess mortality for countries with higher case levels.
col3.metric(
    "Median excess deaths per million, higher case level on Day 0",
    f"{q2.loc[~lower, 'excess_mortality'].median():,.0f}",
    border=True
)

st.divider()


# --------------------------------------------------
# 4. Create the scatter plot
# --------------------------------------------------

st.header("Cases on Day 0 vs excess mortality")

# Display country names only for highlighted countries.
# Other countries remain visible as dots without labels.
q2["label"] = q2["country"].where(q2["code"].isin(highlighted), "")

# Create an interactive scatter plot.
fig = px.scatter(
    q2,
    x="cases_on_day0",
    y="excess_mortality",
    text="label",
    hover_name="country",
    log_x=True,
    labels={
        "cases_on_day0": "New cases per 100k on Day 0 (log scale)",
        "excess_mortality": "Cumulative excess deaths per million (30 June 2020)"
    }
)

# Increase marker size and position country labels above the dots.
fig.update_traces(marker_size=11, textposition="top center")

st.plotly_chart(fig, width="stretch")

st.divider()


# --------------------------------------------------
# 5. Display country-level data
# --------------------------------------------------

st.header("Country-level data")

# Keep the relevant columns and rename them for display.
table = q2[["country", "day0", "cases_on_day0", "excess_mortality"]].rename(columns={
    "country": "Country",
    "day0": "Day 0",
    "cases_on_day0": "New cases per 100k on Day 0",
    "excess_mortality": "Excess deaths per million"
})

# Format dates as YYYY-MM-DD.
table["Day 0"] = table["Day 0"].dt.strftime("%Y-%m-%d")

# Sort countries by excess mortality, from highest to lowest.
# Round numerical values to one decimal place.
st.dataframe(
    table.sort_values("Excess deaths per million", ascending=False).round(1),
    width="stretch",
    hide_index=True
)

# Display data sources and an interpretation warning.
st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
Association does not imply causation.
""")