# Power BI report

Four pages built on the same published files as the [live dashboard](https://ambulance-equity-explorer-chika.streamlit.app/).

| Page | Question it answers |
|---|---|
| Compare services | Do ambulance response times differ between areas of England? |
| One service | Is a service getting faster or slower? |
| Type of area | Do results differ by type of area? |
| A&E records | Which ethnic groups are recorded at A&E? |

> **What this cannot show.** The data describes services and areas, not patients. It cannot show that anyone
> was treated differently because of their ethnicity. With 11 services, it shows patterns, not causes.

![Compare services page](../docs/powerbi/compare-services.png)
![One service page](../docs/powerbi/one-service.png)
![Type of area page](../docs/powerbi/type-of-area.png)
![A&E records page](../docs/powerbi/ae-records.png)

## Open it

- **`ambulance-equity.pbix`** has the data inside. Open it in Power BI Desktop, which is free on Windows.
- **`Ambulance equity.pbip`** is the same report as text files, so changes can be reviewed in Git. It has no
  data until you choose **Refresh**. If Power BI asks how to connect, choose **Anonymous**: the files are public.

The `DataUrl` parameter holds the address of the project files.

## Data model

```mermaid
flowchart LR
    S[Service] --> R[Response results]
    S --> C[Clinical results]
    S --> P[Area profile]
    S --> E[Area ethnicity]
    S --> M[Monthly response]
    S --> B[Known breaks]
    O[Outcome] --> R
    O --> C
    A[Area characteristic] --> P
    A --> E
    D[Calendar] --> M
    X[A&E attendances]
    Y[A&E region]
```

The A&E tables stand apart, because their regions are not ambulance service areas. A&E region has no link to
A&E attendances, so one chart can show every region while another area is chosen.

## Decisions in the measures

- **Averages are never added or averaged again.** A figure appears only for one service and one measure, and
  England uses its own row, not the average of the services.
- **Figures from fewer than 30 patients are left out**, and the chart names the service.
- **Months with no figures are named** above the trend charts, because Power BI joins the line across them.
- **A&E ethnic group and main problem are never combined.** NHS England publishes them as separate tables.

## Checks

I compared every service, area, monthly and A&E figure from the report's measures with the Python dashboard's
figures, and they all matched. The tests in [`test_powerbi.py`](../tests/test_powerbi.py) check that the model
uses columns that exist and the same names and small-number limit as the dashboard.

Sources and licences are listed in the [main README](../README.md#data).
