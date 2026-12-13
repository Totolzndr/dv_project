import importlib

import plotly.express as px
import streamlit as st

from utils import data_loader


st.set_page_config(
    page_title="COVID-19 in Europe",
    page_icon="🌍",
    layout="wide"
)


def refresh():
    st.cache_data.clear()
    importlib.reload(data_loader)


data = data_loader.load_project_data()
countries = data["countries"]
names = dict(zip(countries["code"], countries["country"]))


# Sidebar filters, shared by all pages

with st.sidebar:
    selected = st.multiselect(
        "Countries",
        countries["code"],
        format_func=names.get,
        placeholder="All countries",
        key="selected_countries"
    )
    highlighted = st.multiselect(
        "Highlight countries",
        countries["code"],
        format_func=names.get,
        default=["PRT", "ITA", "SWE", "POL"],
        max_selections=10,  # at most 10 lines in Q1 and Q3 (the Plotly palette has 10 colours)
        key="highlighted_countries"
    )
    st.button("Refresh", icon=":material/refresh:", on_click=refresh, width="stretch")

st.session_state.scope = selected or countries["code"].tolist()
st.session_state.highlighted = highlighted
st.session_state.colors = {
    "Median": "black",
    **dict(zip(map(names.get, highlighted), px.colors.qualitative.Plotly)),
}


MAP_INDICATORS = {
    "Stringency Index": ("stringency", "Blues"),
    "New cases per 100k": ("cases_per_100k", "Blues"),
    "Fully vaccinated (%)": ("fully_vaccinated", "Blues"),
    "Excess deaths per million": ("excess_mortality", "RdBu_r"),
}


def overview():
    scope = st.session_state.scope
    monthly = data["monthly"][data["monthly"]["code"].isin(scope)]
    national = data["day0"][(data["day0"]["order"] == "national") & data["day0"]["code"].isin(scope)]
    last_month = monthly[monthly["month"] == monthly["month"].max()]

    st.title("COVID-19 in Europe")
    st.subheader("Government interventions, mortality and vaccination")

    st.markdown("""
    This project explores the evolution of the COVID-19 pandemic across European
    countries between 2020 and 2022, using data from Our World in Data (OWID) and
    the Oxford COVID-19 Government Response Tracker (OxCGRT).
    """)

    col1, col2, col3 = st.columns(3)
    col1.metric("Countries", len(scope), border=True)
    col2.metric("Stay-at-home order in wave 1", len(national), border=True)
    col3.metric(
        "Fully vaccinated (Dec 2022)",
        f"{last_month['fully_vaccinated'].median():.0f}%",
        border=True
    )

    st.divider()
    st.header("COVID-19 across Europe")

    indicator = st.selectbox("Choose an indicator:", list(MAP_INDICATORS))
    column, colors = MAP_INDICATORS[indicator]

    map_data = monthly.dropna(subset=[column]).copy()
    map_data["month"] = map_data["month"].dt.strftime("%Y-%m")

    if map_data.empty:
        st.warning("No data available for this indicator and these countries.")
    else:
        fig = px.choropleth(
            map_data,
            locations="code",
            color=column,
            hover_name="country",
            animation_frame="month",
            color_continuous_scale=colors,
            range_color=(map_data[column].min(), map_data[column].max()),
            color_continuous_midpoint=0 if colors == "RdBu_r" else None,
            labels={column: indicator, "month": "Month"}
        )
        fig.update_geos(
            projection_type="natural earth",
            lataxis_range=[34, 72],
            lonaxis_range=[-25, 50],
            showcountries=True
        )
        fig.update_layout(height=600, margin={"r": 0, "t": 20, "l": 0, "b": 0})
        st.plotly_chart(fig, width="stretch")
        st.caption("Press play to animate the map month by month.")

    st.divider()
    st.header("Research questions")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("### 1. Interventions and cases")
        st.write("How did COVID-19 cases change after the first major stay-at-home order?")
    with col2:
        st.markdown("### 2. Intervention and mortality")
        st.write("Were orders at lower case levels associated with lower excess mortality?")
    with col3:
        st.markdown("### 3. Vaccination and outcomes")
        st.write("How did restrictions, cases and deaths change as vaccination increased?")


def methods():
    st.title("Data and methods")
    st.markdown(f"""
    **Sources:** [Our World in Data]({data_loader.OWID_URL}) (population, excess mortality,
    vaccination) and [OxCGRT]({data_loader.OXCGRT_URL}) (stay-at-home orders, Stringency
    Index, confirmed cases and deaths).

    - European countries with at least 200,000 inhabitants, January 2020 – December 2022.
    - Daily cases and deaths are 7-day averages per 100,000 inhabitants.
    - Day 0 is the first day of a national stay-at-home requirement (C6M ≥ 2) before July 2020.
      Germany, Bulgaria, Estonia and Russia had only regional orders: question 1 shows them
      dashed and leaves them out of the median.
    - Medians are calculated over the countries chosen in the sidebar.
    - The charts show associations, not causal effects.
    """)


st.navigation(
    [
        st.Page(overview, title="Overview", default=True),
        st.Page("pages/1_Interventions_and_Cases.py", title="1. Interventions and cases"),
        st.Page("pages/2_Intervention_and_Mortality.py", title="2. Intervention and mortality"),
        st.Page("pages/3_Vaccination_and_Outcomes.py", title="3. Vaccination and outcomes"),
        st.Page(methods, title="Data and methods"),
    ],
    position="top"
).run()
