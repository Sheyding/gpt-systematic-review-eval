import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import importlib.util
from pathlib import Path


def load_module(module_name, filename):
    module_path = Path(__file__).with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


adaptation_measure_module = load_module(
    "adaptation_measure_stackedbar", "Adaptation-Measure-Stackedbar.py"
)
adaptation_challenges_module = load_module(
    "adaptation_challenges_stackedbar", "Adaptation-Challenges-Stacked-bar.py"
)
urban_problem_module = load_module("urbanproblem_pie", "Urbanproblem_pie.py")

plot_adaptation_measures_stackedbar = (
    adaptation_measure_module.plot_adaptation_measures_stackedbar
)
plot_challenges_stackedbar = adaptation_challenges_module.plot_challenges_stackedbar
plot_urban_problems_pies = urban_problem_module.plot_urban_problems_pies
get_urban_problem_legend_handles = urban_problem_module.get_urban_problem_legend_handles


def build_figure2_subplot():
    fig = plt.figure(figsize=(18, 12))
    gs = GridSpec(8, 6, figure=fig)
    legend_font_size = plt.rcParams["font.size"] + 2

    pies_gs = gs[0:6, 0:2].subgridspec(3, 2, wspace=0.15, hspace=0.25)
    pie_axes = [
        [fig.add_subplot(pies_gs[0, 0]), fig.add_subplot(pies_gs[0, 1])],
        [fig.add_subplot(pies_gs[1, 0]), fig.add_subplot(pies_gs[1, 1])],
        [fig.add_subplot(pies_gs[2, 0]), fig.add_subplot(pies_gs[2, 1])],
    ]
    plot_urban_problems_pies(axes=pie_axes, show_legend=False)
    pie_axes[0][0].text(
        -0.22,
        1.12,
        "(a)",
        transform=pie_axes[0][0].transAxes,
        fontsize=14,
        fontweight="bold",
        ha="left",
        va="top",
    )

    legend_ax = fig.add_subplot(gs[6:8, 0:2])
    legend_ax.axis("off")
    legend_ax.legend(
        handles=get_urban_problem_legend_handles(),
        title="Urban development constraints Sub-codes",
        loc="center",
        ncol=2,
        fontsize=legend_font_size,
        title_fontsize=legend_font_size,
    )

    ax_adaptation = fig.add_subplot(gs[0:4, 2:6])
    plot_adaptation_measures_stackedbar(ax_adaptation)
    ax_adaptation.text(
        -0.08,
        1.02,
        "(b)",
        transform=ax_adaptation.transAxes,
        fontsize=14,
        fontweight="bold",
        ha="left",
        va="top",
    )

    ax_challenges = fig.add_subplot(gs[4:8, 2:6])
    plot_challenges_stackedbar(ax_challenges)
    ax_challenges.text(
        -0.08,
        1.02,
        "(c)",
        transform=ax_challenges.transAxes,
        fontsize=14,
        fontweight="bold",
        ha="left",
        va="top",
    )

    fig.tight_layout()
    return fig


def main():
    fig = build_figure2_subplot()
    plt.savefig("figure2_subplot.svg", bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
