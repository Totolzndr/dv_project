import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_project_data


# --------------------------------------------------
# 1. Load data and retrieve shared variables
# --------------------------------------------------

data = load_project_data()

# Countries included in the analysis.
scope = st.session_state.scope

# Countries specifically highlighted in the charts.
highlighted = st.session_state.highlighted

# Color assigned to each highlighted country.
colors = st.session_state.colors

q1 = data["q1"]
day0 = data["day0"]

# Map country codes to country names.
names = dict(zip(data["countries"]["code"], data["countries"]["country"]))


# --------------------------------------------------
# 2. Page introduction and summary metrics
# --------------------------------------------------

st.title("1. Government Interventions and COVID-19 Cases")

st.markdown("""
This page shows how COVID-19 case trajectories changed around the first major
stay-at-home requirement. Day 0 is the first day of a national stay-at-home
requirement before July 2020.
""")

# Keep only national orders among the selected countries.
national = day0[(day0["order"] == "national") & day0["code"].isin(scope)]

# Display summary metrics.
col1, col2 = st.columns(2)

col1.metric("Countries with a Day 0", f"{len(national)} of {len(scope)}", border=True)
col2.metric("Observation window", "-30 to +90 days", border=True)

st.divider()


# --------------------------------------------------
# 3. Calculate the median and retrieve country trajectories
# --------------------------------------------------

st.header("COVID-19 cases around the intervention")

# Calculate the median case rate for each relative day.
# Only countries with a national stay-at-home order are included.
median = (
    q1[q1["code"].isin(national["code"])]
    .groupby("days_from_day0", as_index=False)["cases_per_100k"]
    .median()
    .assign(country="Median")
)

# Retrieve the individual trajectories of highlighted countries.
countries = q1[q1["code"].isin(highlighted)]

# Combine the median and highlighted country trajectories.
chart_data = pd.concat([median, countries])

# Remove values below 0.01 because the chart uses a logarithmic y-axis.
chart_data = chart_data[chart_data["cases_per_100k"] >= 0.01]


# --------------------------------------------------
# 4. Prepare grey background trajectories
# --------------------------------------------------

# Retrieve countries included in the general selection (scope),
# but not individually highlighted.
background = q1[q1["code"].isin(scope) & ~q1["code"].isin(highlighted)]

# Remove values that cannot be displayed on the logarithmic scale.
background = background[background["cases_per_100k"] >= 0.01]

# Create a set containing the names of background countries.
grey = set(background["country"])


# --------------------------------------------------
# 5. Identify regional-only and missing interventions
# --------------------------------------------------

# Country codes corresponding to regional-only orders.
regional_codes = set(day0.loc[day0["order"] == "regional only", "code"])

# Highlighted countries with regional-only orders.
dashed = [names[c] for c in highlighted if c in regional_codes]

# Highlighted countries without any recorded order before July 2020.
missing = [names[c] for c in highlighted if c not in set(day0["code"])]


# --------------------------------------------------
# 6. Build the interactive line chart
# --------------------------------------------------

if chart_data.empty:
    st.warning("None of the selected countries had a stay-at-home order before July 2020.")

else:
    # Combine background trajectories and the main chart data.
    # Background countries are placed first so that they are drawn behind.
    fig = px.line(
        pd.concat([background, chart_data]),
        x="days_from_day0",
        y="cases_per_100k",
        color="country",

        # Highlighted countries keep their assigned colors.
        # All background countries receive the same light grey color.
        color_discrete_map={**colors, **dict.fromkeys(grey, "lightgray")},

        log_y=True,

        labels={
            "days_from_day0": "Days relative to Day 0",
            "cases_per_100k": "New cases per 100k (7-day average)",
            "country": "Country"
        }
    )

    # Make the median line thicker.
    fig.update_traces(line_width=3, selector={"name": "Median"})

    # Make background lines thinner, hide them from the legend,
    # and disable their hover information.
    fig.update_traces(
        line_width=1,
        showlegend=False,
        hoverinfo="skip",
        hovertemplate=None,
        selector=lambda trace: trace.name in grey
    )

    # Display regional-only intervention countries with dashed lines.
    fig.update_traces(
        line_dash="dash",
        selector=lambda trace: trace.name in dashed
    )

    # Add a vertical reference line at Day 0.
    fig.add_vline(x=0, line_dash="dash", line_color="gray", annotation_text="Day 0")

    # Configure the logarithmic y-axis and hover behaviour.
    fig.update_yaxes(dtick=1)
    fig.update_layout(hovermode="x unified")

    # Display the chart in Streamlit.
    st.plotly_chart(fig, width="stretch")


# --------------------------------------------------
# 7. Display explanations below the chart
# --------------------------------------------------

if dashed:
    st.caption(f"Dashed lines: only regional stay-at-home orders, not included in the "
               f"median ({', '.join(dashed)}).")

if missing:
    st.caption(f"No stay-at-home order before July 2020: {', '.join(missing)}.")

st.divider()


# --------------------------------------------------
# 8. Display the Day 0 table
# --------------------------------------------------

st.header("First major intervention by country")

# Keep selected countries and sort them by intervention date.
table = day0[day0["code"].isin(scope)].sort_values("day0")

# Select and rename the columns displayed to the user.
table = table[["country", "day0", "order", "cases_on_day0"]].rename(columns={
    "country": "Country",
    "day0": "Day 0",
    "order": "Stay-at-home order",
    "cases_on_day0": "New cases per 100k on Day 0"
})

# Format dates for display.
table["Day 0"] = table["Day 0"].dt.strftime("%Y-%m-%d")

# Display the table.
st.dataframe(table.round(2), width="stretch", hide_index=True)

st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
The chart shows temporal associations and does not establish causality.
""")