---
title: "Ambulance Equity Explorer"
summary: "A map and dashboard comparing England's 11 ambulance services with the ethnic mix, deprivation and rurality of the areas they serve."
stack: ["Python", "SQL", "DuckDB", "GeoPandas", "Streamlit", "Plotly", "pytest", "GitHub Actions"]
highlight: "Mapped all 33,755 neighbourhoods in England to an ambulance service and found average emergency response ranged from 21 to 39 minutes"
repo: "https://github.com/Chika256/ambulance-equity-explorer"
demo: "https://ambulance-equity-explorer-chika.streamlit.app/"
privateCode: false
image: "/images/projects/ambulance-equity-explorer.png"
featured: false
order: 13
category: "data"
---

## Problem

Do ambulance response times and clinical results differ between areas of England, and how do those areas
differ in ethnic mix and deprivation? The data is public, but it sits in separate files that use
different areas, and it is easy to read too much into it.

## What I built

A pipeline that joins NHS England ambulance data to the 2021 Census and the 2025 deprivation indices, and
a dashboard with a map, trends and a labelled scatter chart. A separate page covers A&E attendances by
ethnic group. Rurality, demand and hospital handover delays are shown beside every comparison.

The dashboard says plainly what it cannot show: the data describes services, not patients, so it cannot
show that anyone was treated differently because of their ethnicity.

## Architecture

<ol class="flow">
  <li><strong>Public files</strong> from NHS England, ONS, Nomis and MHCLG</li>
  <li><strong>Area mapping</strong> gives each neighbourhood one ambulance service</li>
  <li><strong>DuckDB and SQL</strong> clean the data and calculate each measure</li>
  <li><strong>Small published files</strong> with tests on every total and share</li>
  <li><strong>Streamlit dashboard</strong> with a map, trends and an A&amp;E page</li>
</ol>

## Hardest part

I found no official lookup from neighbourhoods to ambulance services, so I built one from each service's
description of its area. Three councils are split between two services, and I used old NHS commissioning
boundaries to divide them.

Late on, I found that NHS England publishes two coarser lookups inside a workbook. I used them to test my
mapping: 27,478 of the 27,490 neighbourhoods I could compare agreed. One table seemed to contradict me on
north-east Hampshire, so I traced an earlier edition that supported my choice.

## Results

- **Average emergency response ranged from 21.0 to 38.6 minutes** between services. The three slowest are
  among the four most rural.
- **The services covering the most deprived areas were not the slowest.** The four with the most people in
  deprived areas had the four fastest averages.
- **16.2% of A&E attendances have no ethnic group recorded,** which limits what this data can say.
- My yearly averages match NHS England's published figures for 2025-26.

## What I would do next

Add response times by integrated care board, to see differences within a service. Answering the equity
question properly needs patient-level records with ethnic group, under NHS data access and ethics approval.
