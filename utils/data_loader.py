from pathlib import Path

import pandas as pd
import streamlit as st


# URLs of the two original datasets
OWID_URL = (
    "https://catalog.ourworldindata.org/garden/covid/latest/compact/compact.csv"
)

OXCGRT_URL = (
    "https://raw.githubusercontent.com/OxCGRT/covid-policy-dataset/"
    "main/data/OxCGRT_compact_national_v1.csv"
)

# Path to the local data directory
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# Columns we need from the Our World in Data dataset
OWID_COLUMNS = [
    "country", "code", "continent", "date", "population",
    "excess_mortality_cumulative_per_million",
    "people_fully_vaccinated_per_hundred",
]

# Columns we need from the Oxford COVID-19 Government Response Tracker
OXCGRT_COLUMNS = [
    "CountryName", "CountryCode", "Date",
    "C6M_Stay at home requirements", "C6M_Flag",
    "StringencyIndex_Average", "ConfirmedCases", "ConfirmedDeaths",
]


# Cache the raw data so we do not download and process it every time
@st.cache_data(show_spinner="Loading data...")
def load_raw_data():

    # Local Parquet files
    owid_file = DATA_DIR / "owid_europe.parquet"
    oxford_file = DATA_DIR / "oxcgrt_europe.parquet"

    # If both files already exist, load them instead of downloading again
    if owid_file.exists() and oxford_file.exists():
        return pd.read_parquet(owid_file), pd.read_parquet(oxford_file)

    # Download only the columns we need from OWID
    owid = pd.read_csv(OWID_URL, usecols=OWID_COLUMNS)

    # Convert the date column from text to datetime
    owid["date"] = pd.to_datetime(owid["date"])

    # Keep only European data between January 2020 and December 2022
    owid = owid[
        (owid["continent"] == "Europe")
        & (owid["date"] >= "2020-01-01")
        & (owid["date"] <= "2022-12-31")
    ]

    # Download only the columns we need from Oxford
    oxford = pd.read_csv(OXCGRT_URL, usecols=OXCGRT_COLUMNS)

    # Convert dates from the YYYYMMDD format to datetime
    oxford["Date"] = pd.to_datetime(
        oxford["Date"].astype(str),
        format="%Y%m%d"
    )

    # Make the Kosovo country code consistent with the OWID dataset
    oxford["CountryCode"] = oxford["CountryCode"].replace(
        {"RKS": "OWID_KOS"}
    )

    # Keep only countries present in OWID and dates in our study period
    oxford = oxford[
        oxford["CountryCode"].isin(owid["code"])
        & (oxford["Date"] >= "2020-01-01")
        & (oxford["Date"] <= "2022-12-31")
    ]

    # Create the data directory if it does not exist
    DATA_DIR.mkdir(exist_ok=True)

    # Save the filtered datasets locally in Parquet format
    owid.to_parquet(owid_file, index=False)
    oxford.to_parquet(oxford_file, index=False)

    return owid, oxford


# Cache the processed project data as well
@st.cache_data(show_spinner="Preparing data...")
def load_project_data():

    # Load the two raw datasets
    owid, oxford = load_raw_data()


    # ---------------------------------------------------------
    # 1. List of European countries with at least 200,000 people
    # ---------------------------------------------------------

    countries = (
        owid[owid["population"] >= 200_000]
        .groupby("code", as_index=False)
        .agg(
            country=("country", "first"),
            population=("population", "max")
        )
        .sort_values("country")
    )


    # ---------------------------------------------------------
    # 2. Daily policies, cases and deaths
    # ---------------------------------------------------------

    # Rename Oxford columns to simpler names
    daily = oxford.rename(columns={
        "CountryCode": "code",
        "Date": "date",
        "C6M_Stay at home requirements": "stay_home",
        "C6M_Flag": "stay_home_national",
        "StringencyIndex_Average": "stringency",
    })

    # Add country names and population using the country code
    # Also sort by country and date
    daily = daily.merge(countries, on="code").sort_values(["code", "date"])


    # Calculate daily new cases and deaths, then their 7-day rolling average
    for name, column in [
        ("cases", "ConfirmedCases"),
        ("deaths", "ConfirmedDeaths")
    ]:

        # Difference between today's cumulative total and yesterday's
        new = daily.groupby("code")[column].diff().clip(lower=0)

        # Calculate the rolling 7-day average for each country
        weekly_mean = new.groupby(daily["code"]).transform(
            lambda s: s.rolling(7, 1).mean()
        )

        # Convert the result into a rate per 100,000 inhabitants
        daily[f"{name}_per_100k"] = (
            weekly_mean / daily["population"] * 100_000
        )


    # ---------------------------------------------------------
    # 3. Question 1: first stay-at-home requirement (Day 0)
    # ---------------------------------------------------------

    # Keep stay-at-home requirements of level 2 or higher
    # that were introduced before July 2020
    orders = daily[
        (daily["stay_home"] >= 2)
        & (daily["date"] < "2020-07-01")
    ]

    # Columns needed to identify the first intervention
    columns = ["code", "country", "date", "cases_per_100k"]

    # Countries with a national stay-at-home requirement
    national = (
        orders[orders["stay_home_national"] == 1]
        .drop_duplicates("code")
    )

    # Countries without a national order, but with a regional order
    regional = (
        orders[~orders["code"].isin(national["code"])]
        .drop_duplicates("code")
    )

    # Combine both groups and identify the type of order
    day0 = pd.concat([
        national[columns].assign(order="national"),
        regional[columns].assign(order="regional only"),
    ]).rename(columns={
        "date": "day0",
        "cases_per_100k": "cases_on_day0"
    })


    # Select the daily data around Day 0:
    # 30 days before and 90 days after the intervention
    q1 = daily.merge(
        day0[["code", "day0", "order"]],
        on="code"
    )

    q1["days_from_day0"] = (q1["date"] - q1["day0"]).dt.days

    q1 = q1[q1["days_from_day0"].between(-30, 90)]


    # ---------------------------------------------------------
    # 4. Question 2: excess mortality up to 30 June 2020
    # ---------------------------------------------------------

    excess = (
        owid[owid["date"] <= "2020-06-30"]

        # Keep only rows where excess mortality is available
        .dropna(subset=["excess_mortality_cumulative_per_million"])

        # Sort by date to retrieve the latest available value
        .sort_values("date")

        # Keep the last available cumulative value for each country
        .groupby("code")["excess_mortality_cumulative_per_million"]
        .last()

        # Rename the resulting series
        .rename("excess_mortality")
    )

    # Keep countries with a national order and attach excess mortality
    q2 = day0[day0["order"] == "national"].merge(
        excess,
        left_on="code",
        right_index=True
    )


    # ---------------------------------------------------------
    # 5. Question 3 and map: monthly values for each country
    # ---------------------------------------------------------

    # Convert daily dates into the first day of their respective month
    daily["month"] = (
        daily["date"].dt.to_period("M").dt.to_timestamp()
    )

    owid = owid.assign(
        month=owid["date"].dt.to_period("M").dt.to_timestamp()
    )

    # Calculate monthly averages for restrictions, cases and deaths
    monthly = (
        daily.groupby(["code", "month"], as_index=False)
        .agg(
            stringency=("stringency", "mean"),
            cases_per_100k=("cases_per_100k", "mean"),
            deaths_per_100k=("deaths_per_100k", "mean"),
        )

        # Add vaccination and excess mortality data from OWID
        .merge(
            owid.groupby(["code", "month"], as_index=False).agg(
                fully_vaccinated=(
                    "people_fully_vaccinated_per_hundred",
                    "max"
                ),
                excess_mortality=(
                    "excess_mortality_cumulative_per_million",
                    "last"
                ),
            ),
            on=["code", "month"],
            how="outer",
        )

        # Add country names
        .merge(countries[["code", "country"]], on="code")

        # Sort by country and month
        .sort_values(["code", "month"])
    )


    # ---------------------------------------------------------
    # 6. Handle cumulative indicators and missing values
    # ---------------------------------------------------------

    # These indicators are cumulative, so carry the last reported
    # value forward when a month has no new observation
    cumulative = ["fully_vaccinated", "excess_mortality"]

    monthly[cumulative] = (
        monthly.groupby("code")[cumulative].ffill()
    )

    # Set vaccination coverage to zero before January 2021
    monthly.loc[
        monthly["month"] < "2021-01-01",
        "fully_vaccinated"
    ] = 0


    # Return all prepared datasets for the Streamlit pages
    return {
        "countries": countries,
        "day0": day0,
        "q1": q1,
        "q2": q2,
        "monthly": monthly,
    }