import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_project_data


data = load_project_data()
scope = st.session_state.scope
highlighted = st.session_state.highlighted
colors = st.session_state.colors

q1 = data["q1"]
day0 = data["day0"]
names = dict(zip(data["countries"]["code"], data["countries"]["country"]))


st.title("1. Government Interventions and COVID-19 Cases")

st.markdown("""
This page shows how COVID-19 case trajectories changed around the first major
stay-at-home requirement. Day 0 is the first day of a national stay-at-home
requirement before July 2020.
""")

national = day0[(day0["order"] == "national") & day0["code"].isin(scope)]

col1, col2 = st.columns(2)
col1.metric("Countries with a Day 0", f"{len(national)} of {len(scope)}", border=True)
col2.metric("Observation window", "-30 to +90 days", border=True)

st.divider()


# Cases around Day 0: median of the selected countries and highlighted countries

st.header("COVID-19 cases around the intervention")

median = (
    q1[q1["code"].isin(national["code"])]
    .groupby("days_from_day0", as_index=False)["cases_per_100k"]
    .median()
    .assign(country="Median")
)
countries = q1[q1["code"].isin(highlighted)]
chart_data = pd.concat([median, countries])
chart_data = chart_data[chart_data["cases_per_100k"] >= 0.01]

# grey background lines
background = q1[q1["code"].isin(scope) & ~q1["code"].isin(highlighted)]
background = background[background["cases_per_100k"] >= 0.01]
grey = set(background["country"])

regional_codes = set(day0.loc[day0["order"] == "regional only", "code"])
dashed = [names[c] for c in highlighted if c in regional_codes]
missing = [names[c] for c in highlighted if c not in set(day0["code"])]

if chart_data.empty:
    st.warning("None of the selected countries had a stay-at-home order before July 2020.")
else:
    fig = px.line(
        pd.concat([background, chart_data]),  # background first, so it is drawn behind
        x="days_from_day0",
        y="cases_per_100k",
        color="country",
        color_discrete_map={**colors, **dict.fromkeys(grey, "lightgray")},
        log_y=True,
        labels={
            "days_from_day0": "Days relative to Day 0",
            "cases_per_100k": "New cases per 100k (7-day average)",
            "country": "Country"
        }
    )

    fig.update_traces(line_width=3, selector={"name": "Median"})
    fig.update_traces(line_width=1, showlegend=False, hoverinfo="skip", hovertemplate=None,
                      selector=lambda trace: trace.name in grey)
    fig.update_traces(line_dash="dash", selector=lambda trace: trace.name in dashed)
    fig.add_vline(x=0, line_dash="dash", line_color="gray", annotation_text="Day 0")
    fig.update_yaxes(dtick=1)
    fig.update_layout(hovermode="x unified")

    st.plotly_chart(fig, width="stretch")

if dashed:
    st.caption(f"Dashed lines: only regional stay-at-home orders, not included in the "
               f"median ({', '.join(dashed)}).")
if missing:
    st.caption(f"No stay-at-home order before July 2020: {', '.join(missing)}.")

st.divider()


# Day 0 table

st.header("First major intervention by country")

table = day0[day0["code"].isin(scope)].sort_values("day0")
table = table[["country", "day0", "order", "cases_on_day0"]].rename(columns={
    "country": "Country",
    "day0": "Day 0",
    "order": "Stay-at-home order",
    "cases_on_day0": "New cases per 100k on Day 0"
})
table["Day 0"] = table["Day 0"].dt.strftime("%Y-%m-%d")

st.dataframe(table.round(2), width="stretch", hide_index=True)

st.caption("""
Source: Our World in Data and Oxford COVID-19 Government Response Tracker.
The chart shows temporal associations and does not establish causality.
""")
