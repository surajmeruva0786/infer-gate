"""Render the aggregate accuracy and paired comparison with Vega-Lite."""

import json
from pathlib import Path

from vl_convert import vegalite_to_svg

from evaluate_held_out import REPORT


def plot(report):
    labels = {
        "learned_ranking": "Learned ranking",
        "longest": "Longest-first",
        "oracle": "Hindsight oracle",
    }
    curve = [
        {"share": row["share"], "accuracy": row[key], "series": label}
        for row in report["retrospective"]
        for key, label in labels.items()
    ]
    curve.append(
        {
            "share": report["large_share"],
            "accuracy": report["accuracy"]["frozen"],
            "series": "Frozen threshold",
        }
    )
    intervals = [
        {
            "comparison": label,
            "point": 100 * report["paired"][key]["difference"],
            "low": 100 * report["paired"][key]["ci95"][0],
            "high": 100 * report["paired"][key]["ci95"][1],
        }
        for key, label in (
            ("loss_vs_always_large", "Loss vs always-large"),
            ("gain_vs_longest", "Gain vs longest-first"),
        )
    ]
    first = {
        "width": 430,
        "height": 270,
        "title": f"Held-out ARC ({report['pairs']:,} questions)",
        "data": {"values": curve},
        "encoding": {
            "x": {
                "field": "share",
                "type": "quantitative",
                "axis": {"format": ".0%"},
                "title": "Large-model call share",
                "scale": {"domain": [0, 1]},
            },
            "y": {
                "field": "accuracy",
                "type": "quantitative",
                "axis": {"format": ".0%"},
                "title": "Exact-match accuracy",
                "scale": {"zero": False},
            },
            "color": {
                "field": "series",
                "type": "nominal",
                "title": None,
                "scale": {
                    "domain": [*labels.values(), "Frozen threshold"],
                    "range": ["#3660a8", "#168477", "#818793", "#df921d"],
                },
                "legend": {"orient": "bottom", "columns": 2},
            },
        },
        "layer": [
            {
                "transform": [{"filter": "datum.series !== 'Frozen threshold'"}],
                "mark": {"type": "line", "point": True},
            },
            {
                "transform": [{"filter": "datum.series === 'Frozen threshold'"}],
                "mark": {
                    "type": "point",
                    "shape": "diamond",
                    "size": 110,
                    "filled": True,
                },
            },
        ],
    }
    second = {
        "width": 310,
        "height": 270,
        "title": "Paired 95% intervals",
        "data": {"values": intervals},
        "layer": [
            {
                "data": {"values": [{"zero": 0}]},
                "mark": {"type": "rule", "color": "#818793"},
                "encoding": {"x": {"field": "zero", "type": "quantitative"}},
            },
            {
                "mark": {"type": "rule", "strokeWidth": 2, "color": "#3660a8"},
                "encoding": {
                    "x": {
                        "field": "low",
                        "type": "quantitative",
                        "title": "Accuracy difference (percentage points)",
                    },
                    "x2": {"field": "high"},
                    "y": {"field": "comparison", "type": "nominal", "title": None},
                },
            },
            {
                "mark": {"type": "point", "filled": True, "color": "#3660a8"},
                "encoding": {
                    "x": {"field": "point", "type": "quantitative"},
                    "y": {"field": "comparison", "type": "nominal", "title": None},
                },
            },
        ],
    }
    out = Path(__file__).with_name("benchmarks") / "held-out-accuracy.svg"
    out.parent.mkdir(exist_ok=True)
    svg = vegalite_to_svg(
        {
            "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
            "hconcat": [first, second],
            "spacing": 30,
        }
    )
    out.write_text(svg, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    plot(json.loads(REPORT.read_text(encoding="utf-8")))
