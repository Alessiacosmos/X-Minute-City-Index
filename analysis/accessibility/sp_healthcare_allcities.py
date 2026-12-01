from pathlib import Path

import geopandas as gpd
import pandas as pd
from matplotlib import pyplot as plt
from tqdm import tqdm

from analysis.utils import style_map, country_map


def present_healthcare_score_transfer(
    uni_health_score_descriptor: Path,
    sp_health_score_dir_descriptor: Path,
):
    uni_health_score = gpd.read_file(uni_health_score_descriptor)
    uni_health_score["country"] = uni_health_score["URAU_CODE"].str[:2].map(country_map)

    # extract cities' scores with special healthcare setting.
    sp_health_scores = []
    for idx in tqdm(
        range(len(uni_health_score)), desc="Aggregate special healthcare scores of AOIs"
    ):
        aoi = uni_health_score.iloc[[idx]]
        aoi_id = aoi["URAU_CODE"].values[0]
        aoi_score = extract_accessibility_score_one_aoi(
            aoi_id, sp_health_score_dir_descriptor
        )
        sp_health_scores.append(aoi_score)
    sp_health_scores = pd.DataFrame(sp_health_scores)
    sp_health_scores["country"] = sp_health_scores["URAU_CODE"].str[:2].map(country_map)

    # calculate score
    avg_sp_health_score_per_country = (
        sp_health_scores.groupby("country")[f"{CATEGORY}_weighted"]
        .mean()
        .rename("score")
    )
    avg_uni_health_score_per_country = (
        uni_health_score.groupby("country")[CATEGORY].mean().rename("score")
    )

    # draw it
    fig, ax = plt.subplots(figsize=(4, 5.5))

    x_positions = [1, 2]
    for country, style in style_map.items():
        scores_uni_vs_sp = [
            avg_uni_health_score_per_country.loc[country],
            avg_sp_health_score_per_country.loc[country],
        ]
        ax.plot(
            x_positions,
            scores_uni_vs_sp,
            color=style["color"],
            marker=style["marker"],
            markersize=7,
            markerfacecolor=style["color"],
            markeredgecolor="black",
            linewidth=1.5,
        )
        ax.text(
            x_positions[-1] + 0.1,
            scores_uni_vs_sp[-1],
            country,
            color=style["color"],
            fontsize=9,
            fontweight="bold",
            va="center",
        )

    ax.set_xlim(0.7, len(x_positions) + 0.7)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(["Universal\nparameters", "Country-specific\nparameters"])
    ax.set_ylim(39, 81)
    ax.set_ylabel("Accessibility score")
    ax.tick_params(axis="y")

    ax.set_title(
        "Accessibility score comparison",
        fontsize=10,
    )
    plt.tight_layout()

    plt.savefig(
        output_dir / "sp_score_change_uni_vs_country-spec.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def extract_accessibility_score_one_aoi(
    aoi_id: str,
    aoi_score_dir: Path,
) -> dict[str, float | str]:
    score_city = dict(URAU_CODE=aoi_id)
    score_mode_time_dir = aoi_score_dir / aoi_id / "scores" / f"{MODE}_{TIME}min"

    score_city_mode_time = pd.read_csv(
        score_mode_time_dir / "score_city.csv", index_col=0, header=0
    )
    score_city[f"{CATEGORY}"] = score_city_mode_time.loc["mean", "total_score"]
    score_city[f"{CATEGORY}_weighted"] = score_city_mode_time.loc[
        "sum", "total_score_pop_weighted"
    ]

    return score_city


if __name__ == "__main__":
    MODE, TIME, CATEGORY = "foot-walking", 15, "healthcare"

    result_root_dir = Path(
        "/media/kta/heigit/01_Allgemein/Climate Action/x_min_city/results_20261126/results_90"
    )
    output_dir = Path("experiments/result_analysis_261127/accessibility")

    uni_health_access_score_file = (
        result_root_dir.parent
        / "aggregated_category_scores"
        / f"{MODE}_{TIME}min_category_scores.gpkg"
    )
    sp_health_access_score_dir = result_root_dir.parent / "AHealthSpec"

    present_healthcare_score_transfer(
        uni_health_access_score_file, sp_health_access_score_dir
    )
