# Ambulance equity explorer

A map and dashboard that puts response times and clinical measures for England's 11 ambulance services
beside the ethnic mix, deprivation and rurality of the areas they serve.

**[Open the live dashboard](https://ambulance-equity-explorer-chika.streamlit.app/)**

![The dashboard: a caveat, a map of England shaded by average Category 2 response, and a ranked bar chart of the 11 services](docs/dashboard.png)

> **What this cannot show.** The data describes services and areas, not patients. It cannot show that any
> patient was treated differently because of their ethnicity. With only 11 services, it describes
> patterns. There is no regression, no p-value and no claim of cause and effect.

## Key findings

- **Average emergency (Category 2) response ranged from 21.0 minutes in the North East to 38.6 in the
  East Midlands.** The three slowest services are among the four most rural.
- **The services covering the most deprived areas were not the slowest.** The four with the largest share
  of people in England's most deprived fifth of areas had the four fastest Category 2 averages.
- **London, the most ethnically diverse area, had mixed results:** faster than England for
  life-threatening calls, slightly slower for emergencies.
- **16.2% of A&E attendances have no ethnic group recorded,** more than any recorded group except Any
  White Background.

Each finding has limits, set out in [FINDINGS.md](FINDINGS.md) with the data that would answer the
question properly.

## How it works

1. **Map areas to services** (`mapping/`): gives each of England's 33,755 small areas (LSOAs) one
   ambulance service, with a source for every row. [docs/area_mapping.md](docs/area_mapping.md) lists
   each judgement call and the checks against NHS England's own lookups.
2. **Download** (`ingest/`): fetches each public file and records its address, date, licence and checksum
   in [sources.csv](data/published/sources.csv).
3. **Calculate** (`sql/`): DuckDB views go from raw to cleaned to analysis. Yearly averages use the same
   method as NHS England, and match its published England figures for 2025-26.
4. **Show** (`app.py`, `views/`): a Streamlit dashboard with a map, trends, a labelled scatter and a
   separate A&E page.

## Power BI report

The [`powerbi`](powerbi/README.md) folder holds a four-page Power BI version, as a `.pbix` file and as a
text-based Power BI project. Its figures match the live dashboard.

| Compare services | One service |
|---|---|
| [![Compare services page](docs/powerbi/compare-services.png)](docs/powerbi/compare-services.png) | [![One service page](docs/powerbi/one-service.png)](docs/powerbi/one-service.png) |

| Type of area | A&E records |
|---|---|
| [![Type of area page](docs/powerbi/type-of-area.png)](docs/powerbi/type-of-area.png) | [![A&E records page](docs/powerbi/ae-records.png)](docs/powerbi/ae-records.png) |

To explore it, [download the `.pbix` file](https://github.com/Chika256/ambulance-equity-explorer/raw/main/powerbi/ambulance-equity.pbix)
and open it in Power BI Desktop, which is free on Windows.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

The dashboard uses the small files in `data/published/`. To rebuild them from the original sources:

```
pip install -r requirements-dev.txt
python -m ingest.areas
python -m ingest.files
python -m ingest.build
pytest
```

## Data

All are published under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)
and were downloaded on 25 December 2026.

| Data | Source | Used for |
|---|---|---|
| Ambulance Quality Indicators (AmbSYS, AmbCO) | [NHS England](https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/) | Response times, handovers, clinical measures |
| Ethnic group, table TS021, Census 2021 | [Nomis / ONS](https://www.nomisweb.co.uk/sources/census_2021_bulk) | Ethnic mix of each area |
| English Indices of Deprivation 2025, File 7 | [MHCLG](https://www.gov.uk/government/statistics/english-indices-of-deprivation-2025) | Deprivation and mid-2022 population |
| LSOA lookups, boundaries and rural-urban classification | [ONS Open Geography Portal](https://geoportal.statistics.gov.uk/) | Area mapping, map, rurality |
| Emergency Care Data Set, monthly activity files | [NHS England](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/) | A&E attendances by ethnic group and by complaint |

Contains OS data © Crown copyright and database right 2026.

**Known data problems**

- Response comparisons stop at September 2026, because North East and South Western times are under review
  from 7 October 2026. Other breaks appear under the trend chart.
- Figures based on fewer than 30 patients are left out of the charts.
- NHS England publishes A&E ethnic group and chief complaint separately, so they are never combined here.
- The April 2026 A&E file is published as finalised, but its sheets are labelled provisional.

## Stack

Python, SQL, DuckDB, GeoPandas, Streamlit, Plotly, Power BI, DAX, pytest, Ruff, GitHub Actions. The code is under the
MIT licence.

## What I would do next

- Add response times by integrated care board, to see differences within a service.
- Ask services for their exact boundaries in the three local authorities that are split.
