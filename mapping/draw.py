"""Draw the mapping for review: docs/area_mapping.png.

python -m mapping.draw
"""

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

from mapping.build import HERE, RAW, load

# Neighbouring services never share a colour, and every area is also labelled.
COLOURS = {
    "RX6": "#8fb8ea", "RX7": "#f5b08c", "RX8": "#8ed1bd", "RX9": "#8fb8ea", "RYA": "#d9c2ee",
    "RYC": "#f5b08c", "RRU": "#8ed1bd", "RYD": "#8fb8ea", "RYE": "#f3da85", "RYF": "#8ed1bd",
    "R1F": "#d9c2ee",
}  # fmt: skip
NUDGE = {"RYE": (-8000, 22000), "RX7": (0, -52000), "RRU": (0, 2000)}  # keep labels apart
SPLITS = {"High Peak": "Glossop", "Hart": "North-east Hart", "Vale of White Horse": "Shrivenham"}


def main() -> None:
    names = pd.read_csv(HERE / "services.csv").set_index("service_code")["short_name"]
    shapes = gpd.read_file(RAW / "lsoa_boundaries.geojson")[["LSOA21CD", "geometry"]]
    mapped = shapes.merge(load(), on="LSOA21CD", validate="1:1").to_crs(27700)
    mapped["geometry"] = mapped.buffer(0)
    areas = mapped.dissolve("service_code")
    fig, ax = plt.subplots(figsize=(9, 10.5))
    colours = [COLOURS[code] for code in areas.index]
    areas.plot(ax=ax, color=colours, edgecolor="#444444", linewidth=0.7)
    for code, point in areas.representative_point().items():
        if code != "R1F":
            dx, dy = NUDGE.get(code, (0, 0))
            ax.annotate(
                names[code], (point.x + dx, point.y + dy), ha="center", fontsize=10, weight="bold"
            )
    ax.annotate("Isle of Wight", (446000, 84000), (470000, 62000), fontsize=9,
                arrowprops={"arrowstyle": "-", "color": "#444444"})  # fmt: skip
    offsets = {"High Peak": (-150000, 25000), "Hart": (120000, -100000),
               "Vale of White Horse": (-190000, 45000)}  # fmt: skip
    for lad, group in mapped[mapped["split"]].groupby("LAD26NM"):
        group.plot(ax=ax, color="#c0392b", edgecolor="none")
        centre = group.union_all().centroid
        dx, dy = offsets[lad]
        ax.annotate(
            f"Split: {SPLITS[lad]}",
            (centre.x, centre.y),
            (centre.x + dx, centre.y + dy),
            fontsize=9,
            color="#c0392b",
            arrowprops={"arrowstyle": "-", "color": "#c0392b"},
        )
    ax.set_title("Proposed ambulance service areas, built from LSOAs", loc="left", fontsize=13)
    ax.set_axis_off()
    fig.text(0.02, 0.01, "Source: Office for National Statistics, Open Government Licence v3.0. "
             "Contains OS data © Crown copyright and database right 2026.", fontsize=7)  # fmt: skip
    fig.savefig("docs/area_mapping.png", dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
