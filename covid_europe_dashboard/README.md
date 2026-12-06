# COVID-19 in Europe Dashboard

Interactive Streamlit dashboard exploring the evolution of COVID-19 in Europe between 2020 and 2022.

The project focuses on three research questions:

1. **Government interventions and COVID-19 cases:** How did COVID-19 case trajectories change following major stay-at-home interventions?
2. **Intervention timing and excess mortality:** Were countries introducing interventions at lower case levels associated with lower excess mortality?
3. **Vaccination and outcomes:** How did government restrictions, vaccination coverage and epidemiological outcomes evolve together?

## Data sources

- [Our World in Data (OWID)](https://ourworldindata.org/coronavirus)
- [Oxford COVID-19 Government Response Tracker (OxCGRT)](https://github.com/OxCGRT/covid-policy-dataset)

The dashboard downloads the datasets directly from their online sources.

## Installation

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the dashboard

From the project root directory, run:

```bash
streamlit run app.py
```

Streamlit will open the dashboard in your browser.

## Project structure

```text
covid_europe_dashboard/
│
├── app.py
├── requirements.txt
├── README.md
│
├── utils/
│   ├── __init__.py
│   └── data_loader.py
│
└── pages/
    ├── 1_Interventions_and_Cases.py
    ├── 2_Intervention_and_Mortality.py
    └── 3_Vaccination_and_Outcomes.py
```

## Notes

- The analysis focuses on European countries between January 2020 and December 2022.
- Data is downloaded automatically when the dashboard is launched.
- The dashboard uses Streamlit's caching mechanism to avoid unnecessary repeated downloads.
- The visualizations are descriptive and exploratory: observed associations do not necessarily imply causal relationships.