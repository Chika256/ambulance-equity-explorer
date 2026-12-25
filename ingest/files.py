"""Download the published files: ambulance indicators, census, deprivation and A&E data.

    python -m ingest.files

NHS England adds a random ending to each file name, so the addresses are fixed here. To update,
copy the new addresses from the pages named in the README.
"""

import requests

from ingest.store import save

NHS = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/"
FILES = {
    "ambsys.csv": NHS + "2026/12/AmbSYS-to-Nov-2026-al53y.csv",
    "ambco.csv": NHS + "2026/12/AmbCO-until-2026-July-324jk.csv",
    "census_ts021.zip": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts021.zip",
    "iod2025.csv": "https://assets.publishing.service.gov.uk/media/691ded56d140bbbaa59a2a7d/"
    "File_7_IoD2025_All_Ranks_Scores_Deciles_Population_Denominators.csv",
}
# Finalised monthly A&E files. The provisional month is left out because it will be revised.
AE_MONTHS = {
    "2025-11": "2026/01/ECDS_Activity_Finalised_November_2025_4bEkK9.xlsx",
    "2025-12": "2026/02/ECDS_Activity_Finalised_2026-02-05_102029_9X7WT3.xlsx",
    "2026-01": "2026/03/ECDS_Activity_Finalised_2026-03-05_Jan26_SS2YR4.xlsx",
    "2026-02": "2026/04/ECDS_Activity_Finalised_2026-04-08_Feb_26_111422_Y76H1U.xlsx",
    "2026-03": "2026/05/ECDS_Activity_Finalised_2026-05-07_March_26_151416_4VYI1Y.xlsx",
    "2026-04": "2026/06/ECDS_Activity_Finalised_Apr_26_2026-06-05_132017_OFX88K.xlsx",
    "2026-05": "2026/07/ECDS_Activity_Finalised_May_26_2026-07-03_093124_MD1TMV.xlsx",
    "2026-06": "2026/08/ECDS_Activity_Finalised_Jun_2026-08-06_093710_LZUJTK.xlsx",
    "2026-07": "2026/09/ECDS_Activity_Finalised_Jul_2026-09-04_092210_P5T6MU.xlsx",
    "2026-08": "2026/10/ECDS_Activity_Finalised_Aug_2026-10-05_122204_PABGVW.xlsx",
    "2026-09": "2026/11/ECDS_Activity_Finalised_Sept_2026-11-05_055805_P1VQ2B.xlsx",
    "2026-10": "2026/12/ECDS_Activity_Finalised_Oct_2026_133329_BOTJJI.xlsx",
}


def fetch(url: str) -> tuple[str, bytes]:
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
    response.raise_for_status()
    return url, response.content


def main() -> None:
    urls = FILES | {f"ae_{month}.xlsx": NHS + path for month, path in AE_MONTHS.items()}
    save({name: (lambda url=url: fetch(url)) for name, url in urls.items()})


if __name__ == "__main__":
    main()
