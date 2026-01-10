import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

from AdapMeasure_stackedbar import plot_adaptation_measures_stackedbar
from Challenges_Stackedbar import plot_challenges_stackedbar
from Urbanproblem_pie import plot_urban_problems_pies, get_urban_problem_legend_handles


def build_figure2_subplot():
    fig = plt.figure(figsize=(18, 12))
    gs = GridSpec(8, 6, figure=fig)

    pies_gs = gs[1:6, 0:2].subgridspec(3, 2, wspace=0.15, hspace=0.25)
    pie_axes = [
        [fig.add_subplot(pies_gs[0, 0]), fig.add_subplot(pies_gs[0, 1])],
        [fig.add_subplot(pies_gs[1, 0]), fig.add_subplot(pies_gs[1, 1])],
        [fig.add_subplot(pies_gs[2, 0]), fig.add_subplot(pies_gs[2, 1])],
    ]
    fig.text(
        0.17,
        0.97,
        "Distribution of urban problems based on continents",
        ha="center",
        va="top",
        fontsize=12,
    )
    plot_urban_problems_pies(axes=pie_axes, show_legend=False)

    legend_ax = fig.add_subplot(gs[6:8, 0:2])
    legend_ax.axis("off")
    legend_ax.legend(
        handles=get_urban_problem_legend_handles(),
        title="Problem Type",
        loc="center",
        ncol=2,
    )

    ax_adaptation = fig.add_subplot(gs[0:4, 2:6])
    plot_adaptation_measures_stackedbar(ax_adaptation)

    ax_challenges = fig.add_subplot(gs[4:8, 2:6])
    plot_challenges_stackedbar(ax_challenges)

    fig.tight_layout()
    return fig


def main():
    fig = build_figure2_subplot()
    plt.savefig("figure2_subplot.svg", bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
