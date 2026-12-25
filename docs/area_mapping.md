# Which ambulance service covers which area

**Status: reviewed on 25 December 2026 and used throughout the project.**

I found no official lookup from small areas to ambulance services, so this one is built from each
service's own description of its area. NHS England does publish two coarser lookups, for NHS
commissioning areas. I found them after building this one and used them to check it (see below). It gives every one of England's 33,755 LSOAs (Census
2021 neighbourhoods) exactly one of the 11 services in NHS England's Ambulance Quality Indicators.

![Map of the 11 service areas with the three split local authorities marked](area_mapping.png)

## How it works

1. `mapping/local_authorities.csv` gives each of the 296 local authorities a service and a source.
2. `mapping/splits.csv` divides the three that are shared between two services.
3. `mapping/build.py` applies both to the ONS lookup (April 2026 boundaries).

Local authorities are used instead of integrated care boards because six boards are shared between
services. The full list of areas and sources for each service is in `mapping/services.csv`.

## Result

| Service | LSOAs | People, mid-2022 | Population the service states |
|---|---:|---:|---|
| London | 4,994 | 8,869,043 | |
| North West | 4,588 | 7,549,188 | [Over 7.5 million](https://www.nwas.nhs.uk/about/strategy/where-we-are-today/our-population-and-geography/) |
| East of England | 3,758 | 6,401,418 | [Around 6.3 million](https://www.eastamb.nhs.uk/about-us) |
| West Midlands | 3,574 | 6,017,026 | [Six million](https://www.wmas.nhs.uk/about-us/our-trust/who-we-are/) |
| South Western | 3,411 | 5,773,639 | [Over 5.5 million](https://www.swast.nhs.uk/about-us) |
| East Midlands | 3,036 | 5,229,192 | |
| Yorkshire | 3,145 | 5,209,663 | [Over five million](https://www.yas.nhs.uk/about-us/about-us/) |
| South East Coast | 2,960 | 4,993,253 | |
| South Central | 2,518 | 4,246,859 | [4.4 million](https://www.scas.nhs.uk/about-scas/) |
| North East | 1,682 | 2,682,069 | |
| Isle of Wight | 89 | 140,779 | |
| **England** | **33,755** | **57,112,129** | |

The stated figures are a rough check only, as services rarely say which year they refer to. A blank
means I did not find a figure on the pages I used.

## Judgement calls

### Local authorities split between two services

| Local authority | Part | Service | People | Why |
|---|---|---|---:|---|
| High Peak | Glossop area (21 LSOAs) | North West | 33,470 | [North West](https://www.nwas.nhs.uk/about/strategy/where-we-are-today/our-population-and-geography/) lists "Glossop (Derbyshire)". The rest is East Midlands. |
| Hart | North-east part (45 LSOAs) | South East Coast | 75,601 | [South East Coast](https://www.secamb.nhs.uk/what-we-do/about-us/) lists "North East Hampshire". The rest is South Central. |
| Vale of White Horse | Shrivenham and Watchfield (4 LSOAs) | South Western | 6,702 | [South Western](https://www.swast.nhs.uk/services-we-provide-communities-we-serve) lists "Swindon (plus Watchfield and Shrivenham)". The rest is South Central. |

The services name these places but do not publish exact lines. **I assumed the lines follow the 2020 NHS
commissioning areas** (Tameside and Glossop; North East Hampshire and Farnham; Bath and North East
Somerset, Swindon and Wiltshire). This is the weakest part of the mapping.

### Areas where the integrated care board points to a different service

| Area | Service used | Why |
|---|---|---|
| Rushmoor | South East Coast | It is all in the former North East Hampshire area, and [South East Coast has a station in Farnborough](https://www.secamb.nhs.uk/our-locations/). |
| Cumberland, Westmorland and Furness | North West | North West lists Cumbria. North East does not. |
| North Lincolnshire, North East Lincolnshire | East Midlands | East Midlands [reports on Scunthorpe and Grimsby](https://www.nelincs.gov.uk/assets/uploads/2024/06/7.-East-Midlands-Ambulance-Service-NE.Lincolnshire.pdf). Yorkshire mentions these areas only for NHS 111. |
| Milton Keynes | South Central | South Central [lists its care system](https://www.scas.nhs.uk/wp-content/uploads/2026/07/SCAS-Quality-Accounts-Report-2025-26-1.pdf) among those it serves. |
| Buckinghamshire, four LSOAs | South Central | The county is South Central, though these four are in a mostly East of England board. |
| North Yorkshire, three LSOAs | Yorkshire | The county is Yorkshire, though these three are in the Lancashire and South Cumbria board. |
| Isle of Wight | Isle of Wight NHS Trust | It [runs its own ambulance service](https://www.cqc.org.uk/provider/R1F/reports/AP28059/emergency-and-urgent-care) and reports separately. |

## Checked against NHS England's own lookups

Both are tabs in the [AmbSYS time series workbook](https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/).

**2021 commissioning areas.** Of 33,755 LSOAs, 27,490 sit in an area whose code did not change between
the 2020 file used here and the 2021 list, so they can be compared directly. 27,478 agree. The 12 that
differ are:

- Nine LSOAs in North Northamptonshire (17,165 people), which the list gives to East of England as part
  of Cambridgeshire and Peterborough. I kept East Midlands, which says it covers Northamptonshire.
- Three LSOAs in North Yorkshire (6,193 people), which the list gives to North West as part of Morecambe
  Bay. I kept Yorkshire.

**2026 integrated care boards.** This table shows which service answered Category 2 calls in each board.
The mapping finds the same services in every board except two:

- The three North Yorkshire LSOAs above.
- **Hampshire and Isle of Wight**, where the table shows no South East Coast calls but the mapping gives
  South East Coast 8.7% of people (Rushmoor and north-east Hart). I kept South East Coast, because an
  [earlier edition](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/03/AmbSYS-Time-Series-until-20260228-LB32C.xlsx)
  has a separate row for Frimley, the board that then included North East Hampshire. It gives South
  Central 40% of calls there. The mapping gives South Central 57% of the people. If North East Hampshire
  were South Central too, that would be 80%. The remaining gap may be because calls are not spread
  evenly over people, but I cannot confirm that.

The 2021 list also gives all of Frimley to South East Coast. The mapping gives East Berkshire to South
Central, which lists Berkshire and answers every call in the 2026 Thames Valley row.

## Limits

- Crews cross boundaries to reach the nearest patient. The map shows who is responsible for an area, not
  who attended each call.
- Boundaries are as described in December 2026. Past figures may cover slightly different areas.
