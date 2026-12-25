"""Give every English LSOA one ambulance service.

    python -m mapping.build

Each local authority has a service in local_authorities.csv. The few that are shared between two
services are divided in splits.csv, using the 2020 NHS commissioning areas.
"""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
RAW = Path("data/raw")
OUTPUT = Path("data/lsoa_service.csv")


def assign(
    lookup: pd.DataFrame, ccg: pd.DataFrame, authorities: pd.DataFrame, splits: pd.DataFrame
) -> pd.DataFrame:
    """lookup: LSOA21CD, LAD26CD, LAD26NM. ccg: LSOA21CD, CCG20NM (may repeat an LSOA)."""
    services = authorities.set_index("lad_code")["service_code"]
    result = lookup.assign(service_code=lookup["LAD26CD"].map(services), split=False)
    for rule in splits.itertuples():
        inside = set(ccg.loc[ccg["CCG20NM"] == rule.ccg_2020_name, "LSOA21CD"])
        chosen = (result["LAD26NM"] == rule.lad_name) & result["LSOA21CD"].isin(inside)
        if not chosen.any():
            raise ValueError(f"no LSOAs match the split for {rule.lad_name}")
        result.loc[chosen, ["service_code", "split"]] = [rule.service_code, True]
    if result["service_code"].isna().any():
        missing = result.loc[result["service_code"].isna(), "LAD26NM"].unique()
        raise ValueError(f"no service for {list(missing)}")
    return result


def load() -> pd.DataFrame:
    links = pd.read_csv(RAW / "lsoa11_lsoa21.csv").merge(
        pd.read_csv(RAW / "lsoa11_ccg20.csv"), on="LSOA11CD"
    )
    return assign(
        pd.read_csv(RAW / "lsoa_lookup.csv"),
        links[["LSOA21CD", "CCG20NM"]].drop_duplicates(),
        pd.read_csv(HERE / "local_authorities.csv"),
        pd.read_csv(HERE / "splits.csv"),
    )


if __name__ == "__main__":
    mapped = load()
    mapped.to_csv(OUTPUT, index=False)
    print(mapped["service_code"].value_counts().to_string())
