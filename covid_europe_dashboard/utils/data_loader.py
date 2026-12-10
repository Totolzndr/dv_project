from pathlib import Path

import pandas as pd
import streamlit as st


OWID_URL = (
    "https://catalog.ourworldindata.org/garden/covid/latest/compact/compact.csv"
)

OXCGRT_URL = (
    "https://raw.githubusercontent.com/OxCGRT/covid-policy-dataset/"
    "main/data/OxCGRT_compact_national_v1.csv"
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

OWID_COLUMNS = [
    "country", "code", "continent", "date", "population",
    "excess_mortality_cumulative_per_million", "people_fully_vaccinated_per_hundred",
]

OXCGRT_COLUMNS = [
    "CountryName", "CountryCode", "Date", "C6M_Stay at home requirements", "C6M_Flag",
    "StringencyIndex_Average", "ConfirmedCases", "ConfirmedDeaths",
]


@st.cache_data(show_spinner="Loading data...")
def load_raw_data():
    owid_file = DATA_DIR / "owid_europe.parquet"
    oxford_file = DATA_DIR / "oxcgrt_europe.parquet"

    if owid_file.exists() and oxford_file.exists():
        return pd.read_parquet(owid_file), pd.read_parquet(oxford_file)

    owid = pd.read_csv(OWID_URL, usecols=OWID_COLUMNS)
    owid["date"] = pd.to_datetime(owid["date"])
    owid = owid[
        (owid["continent"] == "Europe")
        & (owid["date"] >= "2020-01-01")
        & (owid["date"] <= "2022-12-31")
    ]

    oxford = pd.read_csv(OXCGRT_URL, usecols=OXCGRT_COLUMNS)
    oxford["Date"] = pd.to_datetime(oxford["Date"].astype(str), format="%Y%m%d")
    oxford["CountryCode"] = oxford["CountryCode"].replace({"RKS": "OWID_KOS"})
    oxford = oxford[
        oxford["CountryCode"].isin(owid["code"])
        & (oxford["Date"] >= "2020-01-01")
        & (oxford["Date"] <= "2022-12-31")
    ]

    DATA_DIR.mkdir(exist_ok=True)
    owid.to_parquet(owid_file, index=False)
    oxford.to_parquet(oxford_file, index=False)
    return owid, oxford


@st.cache_data(show_spinner="Preparing data...")
def load_project_data():
    owid, oxford = load_raw_data()

    # European countries with at least 200,000 inhabitants
    countries = (
        owid[owid["population"] >= 200_000]
        .groupby("code", as_index=False)
        .agg(country=("country", "first"), population=("population", "max"))
        .sort_values("country")
    )

    # Daily policies, cases and deaths (7-day average per 100k)
    daily = oxford.rename(columns={
        "CountryCode": "code",
        "Date": "date",
        "C6M_Stay at home requirements": "stay_home",
        "C6M_Flag": "stay_home_national",
        "StringencyIndex_Average": "stringency",
    })
    daily = daily.merge(countries, on="code").sort_values(["code", "date"])

    for name, column in [("cases", "ConfirmedCases"), ("deaths", "ConfirmedDeaths")]:
        new = daily.groupby("code")[column].diff().clip(lower=0)
        weekly_mean = new.groupby(daily["code"]).transform(lambda s: s.rolling(7, 1).mean())
        daily[f"{name}_per_100k"] = weekly_mean / daily["population"] * 100_000

    # Question 1: first stay-at-home requirement before July 2020 (Day 0)
    orders = daily[(daily["stay_home"] >= 2) & (daily["date"] < "2020-07-01")]
    columns = ["code", "country", "date", "cases_per_100k"]

    national = orders[orders["stay_home_national"] == 1].drop_duplicates("code")
    regional = orders[~orders["code"].isin(national["code"])].drop_duplicates("code")

    day0 = pd.concat([
        national[columns].assign(order="national"),
        regional[columns].assign(order="regional only"),
    ]).rename(columns={"date": "day0", "cases_per_100k": "cases_on_day0"})

    q1 = daily.merge(day0[["code", "day0", "order"]], on="code")
    q1["days_from_day0"] = (q1["date"] - q1["day0"]).dt.days
    q1 = q1[q1["days_from_day0"].between(-30, 90)]

    # Question 2: excess mortality up to 30 June 2020
    excess = (
        owid[owid["date"] <= "2020-06-30"]
        .dropna(subset=["excess_mortality_cumulative_per_million"])
        .sort_values("date")
        .groupby("code")["excess_mortality_cumulative_per_million"]
        .last()
        .rename("excess_mortality")
    )
    q2 = day0[day0["order"] == "national"].merge(excess, left_on="code", right_index=True)

    # Question 3 and map: monthly values per country
    daily["month"] = daily["date"].dt.to_period("M").dt.to_timestamp()
    owid = owid.assign(month=owid["date"].dt.to_period("M").dt.to_timestamp())

    monthly = (
        daily.groupby(["code", "month"], as_index=False)
        .agg(
            stringency=("stringency", "mean"),
            cases_per_100k=("cases_per_100k", "mean"),
            deaths_per_100k=("deaths_per_100k", "mean"),
        )
        .merge(
            owid.groupby(["code", "month"], as_index=False).agg(
                fully_vaccinated=("people_fully_vaccinated_per_hundred", "max"),
                excess_mortality=("excess_mortality_cumulative_per_million", "last"),
            ),
            on=["code", "month"],
            how="outer",
        )
        .merge(countries[["code", "country"]], on="code")
        .sort_values(["code", "month"])
    )

    # Cumulative values: carry the last report forward; no vaccines before 2021
    cumulative = ["fully_vaccinated", "excess_mortality"]
    monthly[cumulative] = monthly.groupby("code")[cumulative].ffill()
    monthly.loc[monthly["month"] < "2021-01-01", "fully_vaccinated"] = 0

    return {
        "countries": countries,
        "day0": day0,
        "q1": q1,
        "q2": q2,
        "monthly": monthly,
    }
