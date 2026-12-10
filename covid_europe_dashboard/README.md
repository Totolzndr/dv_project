# COVID-19 in Europe Dashboard

Streamlit dashboard exploring COVID-19 in 41 European countries between
January 2020 and December 2022.

The dashboard has one page per research question:

1. **Interventions and cases:** How did COVID-19 case trajectories change after
   the first major stay-at-home order?
2. **Intervention and mortality:** Were countries that introduced stay-at-home
   orders at lower case levels associated with lower excess mortality?
3. **Vaccination and outcomes:** How did restrictions, cases and deaths change
   as vaccination coverage increased?

The **Overview** page has an animated map of Europe, and **Data and methods**
lists the sources and preparation steps.

## Sidebar

- **Countries:** countries used for the medians; leave it empty for all 41.
- **Highlight countries:** up to six countries drawn as separate lines.
- **Refresh:** reloads the data.

## Data sources

- [Our World in Data (OWID)](https://ourworldindata.org/coronavirus):
  population, cumulative excess mortality, share fully vaccinated.
- [Oxford COVID-19 Government Response Tracker (OxCGRT)](https://github.com/OxCGRT/covid-policy-dataset):
  stay-at-home requirements, Stringency Index, confirmed cases and deaths.

On the first run the dashboard downloads both datasets and saves the European
rows as Parquet files in `data/`. Later runs read those files. Delete `data/`
to download fresh copies.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run the dashboard

```bash
streamlit run app.py
```

## Project structure

```text
covid_europe_dashboard/
├── app.py                    # sidebar, Overview and Data and methods
├── pages/
│   ├── 1_Interventions_and_Cases.py
│   ├── 2_Intervention_and_Mortality.py
│   └── 3_Vaccination_and_Outcomes.py
├── utils/
│   └── data_loader.py        # loads and prepares the data
├── requirements.txt
├── .streamlit/config.toml    # light theme
└── data/                     # local copies of the two datasets
```

## Notes

- **Day 0** is a country's first day with a national stay-at-home requirement
  (OxCGRT `C6M ≥ 2` with `C6M_Flag = 1`) before July 2020. 24 of the 41
  countries have one. Germany, Bulgaria, Estonia and Russia had only regional
  orders: question 1 shows them dashed and leaves them out of the median.
- Daily cases and deaths are 7-day averages per 100,000 inhabitants, computed
  from OxCGRT's cumulative counts.
- The charts show associations, not causal effects.
