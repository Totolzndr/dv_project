import pandas as pd
import streamlit as st


OWID_URL = (
    "https://catalog.ourworldindata.org/garden/covid/latest/compact/compact.csv"
)

OXCGRT_URL = (
    "https://raw.githubusercontent.com/OxCGRT/covid-policy-dataset/"
    "main/data/OxCGRT_compact_national_v1.csv"
)


@st.cache_data
def load_project_data():

    # --------------------------------------------------
    # 1. Load datasets
    # --------------------------------------------------

    owid = pd.read_csv(OWID_URL)
    oxford = pd.read_csv(OXCGRT_URL)

    owid["date"] = pd.to_datetime(owid["date"])
    oxford["Date"] = pd.to_datetime(
        oxford["Date"].astype(str),
        format="%Y%m%d"
    )

    # --------------------------------------------------
    # 2. Keep European countries
    # --------------------------------------------------

    owid = owid[
        (owid["continent"] == "Europe")
        & (owid["date"] >= "2020-01-01")
        & (owid["date"] <= "2022-12-31")
    ].copy()

    oxford = oxford[
        (oxford["Date"] >= "2020-01-01")
        & (oxford["Date"] <= "2022-12-31")
    ].copy()

    # --------------------------------------------------
    # 3. Question 1:
    # First major stay-at-home intervention
    # --------------------------------------------------

    interventions = oxford[
        (oxford["C6M_Stay at home requirements"] >= 2)
        & (oxford["C6M_Flag"] == 1)
    ].copy()

    interventions = interventions.sort_values("Date")

    day0 = (
        interventions
        .groupby("CountryCode")
        .first()
        .reset_index()
    )

    day0 = day0[
        day0["Date"] < "2020-07-01"
    ].copy()

    day0 = day0[
        ["CountryCode", "CountryName", "Date"]
    ].rename(columns={"Date": "day0"})

    mortality_columns = [
        "excess_mortality",
        "excess_mortality_cumulative",
        "excess_mortality_cumulative_per_million",
        "excess_mortality_cumulative_absolute"
    ]

    for column in mortality_columns:
        if column in owid.columns:
            values = (
                owid[
                    (owid["code"].isin(day0["CountryCode"]))
                    & (owid["date"] <= "2020-06-30")
                ]
                .sort_values("date")
                .groupby("code")[column]
                .last()
            )

            print(
                column,
                "->",
                values.notna().sum(),
                "countries with data"
            )

    # Match intervention dates with OWID data
    q1 = owid.merge(
        day0,
        left_on="code",
        right_on="CountryCode",
        how="inner"
    )

    q1["days_from_intervention"] = (
        q1["date"] - q1["day0"]
    ).dt.days

    q1 = q1[
        (q1["days_from_intervention"] >= -30)
        & (q1["days_from_intervention"] <= 60)
    ].copy()

    # --------------------------------------------------
    # 4. Question 2:
    # Intervention timing and excess mortality
    # --------------------------------------------------

    cases_day0 = owid.merge(
        day0,
        left_on="code",
        right_on="CountryCode",
        how="inner"
    )

    cases_day0 = cases_day0[
        cases_day0["date"] == cases_day0["day0"]
    ].copy()

    cases_day0 = cases_day0[
        cases_day0["date"] == cases_day0["day0"]
    ].copy()

    mortality = owid[
        owid["date"] <= "2020-06-30"
    ].copy()

    mortality = mortality.dropna(
        subset=["excess_mortality_cumulative_per_million"]
    )

    mortality = mortality.sort_values("date")

    mortality = (
        mortality
        .groupby("code", as_index=False)
        .agg(
            mortality_date=("date", "last"),
            excess_mortality_cumulative_per_million=(
                "excess_mortality_cumulative_per_million",
                "last"
            )
        )
    )

    q2 = cases_day0.merge(
        mortality[
            [
                "code",
                "mortality_date",
                "excess_mortality_cumulative_per_million"
            ]
        ],
        on="code",
        how="inner",
        suffixes=("", "_mortality")
    )

    q2 = q2[
        [
            "CountryName",
            "CountryCode",
            "day0",
            "new_cases_smoothed_per_million",
            "mortality_date",
            "excess_mortality_cumulative_per_million_mortality"
        ]
    ].rename(
        columns={
            "excess_mortality_cumulative_per_million_mortality":
            "excess_mortality_cumulative_per_million"
        }
    ).dropna()

    # --------------------------------------------------
    # 5. Question 3:
    # Vaccination, restrictions and outcomes
    # --------------------------------------------------

    owid["month"] = owid["date"].dt.to_period("M")

    oxford["month"] = oxford["Date"].dt.to_period("M")

    monthly_owid = (
        owid
        .groupby(["code", "month"])
        .agg({
            "people_fully_vaccinated_per_hundred": "mean",
            "new_cases_smoothed_per_million": "mean",
            "new_deaths_smoothed_per_million": "mean"
        })
        .reset_index()
    )

    monthly_oxford = (
        oxford
        .groupby(["CountryCode", "month"])
        .agg({
            "StringencyIndex_Average": "mean"
        })
        .reset_index()
    )

    monthly_oxford = monthly_oxford.rename(
        columns={"CountryCode": "code"}
    )

    monthly = monthly_owid.merge(
        monthly_oxford,
        on=["code", "month"],
        how="inner"
    )

    q3 = (
        monthly
        .groupby("month")
        .agg({
            "StringencyIndex_Average": "median",
            "people_fully_vaccinated_per_hundred": "median",
            "new_cases_smoothed_per_million": "median",
            "new_deaths_smoothed_per_million": "median"
        })
        .reset_index()
    )

    q3["month"] = q3["month"].astype(str)

    # --------------------------------------------------
    # 6. Return all prepared datasets
    # --------------------------------------------------

    return {
        "owid": owid,
        "oxford": oxford,
        "day0": day0,
        "q1": q1,
        "q2": q2,
        "q3": q3
    }