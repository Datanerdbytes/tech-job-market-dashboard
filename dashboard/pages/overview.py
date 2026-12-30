"""Overview page: KPI strip, postings trend + salary envelope, remote-policy
snapshot, seniority salary ranges, top-skills and top-companies panels."""

from typing import NamedTuple

import dash_mantine_components as dmc
import pandas as pd
from dash import register_page
from dash_iconify import DashIconify

from data import loader
from theme import AMBER, PURPLE, SERIES

SALARY_SCALE_MIN, SALARY_SCALE_MAX = 80_000, 240_000
SALARY_SCALE_MID = (SALARY_SCALE_MIN + SALARY_SCALE_MAX) / 2
GRADIENT = f"linear-gradient(90deg, {SERIES[1]}, {PURPLE})"


class SalaryRange(NamedTuple):
    floor: float
    ceiling: float


def _money_k(value) -> str:
    return f"${value / 1000:.0f}k"


def _avg_range(kpis: dict) -> SalaryRange:
    return SalaryRange(kpis["avg_salary_min"], kpis["avg_salary_max"])


def provenance_link(dataset: str) -> dmc.Anchor:
    """Small link to the dataset's provenance card on the Data Notes page."""
    return dmc.Anchor(
        dmc.ActionIcon(
            DashIconify(icon="solar:square-code-bold", width=16),
            variant="subtle",
            color="gray",
            size="sm",
            **{"aria-label": "View SQL and provenance", "data-tooltip": "View SQL & provenance"},
        ),
        href=f"/notes#note-{dataset}",
    )


register_page(__name__, path="/", name="Overview", title="Overview · Tech Job Market")

# Data is fetched inside the builder functions (called per page render), so a
# snapshot refresh shows up on the next page load without a server restart.


def _scale_percent(value) -> float:
    span = SALARY_SCALE_MAX - SALARY_SCALE_MIN
    return max(0.0, min(100.0, (value - SALARY_SCALE_MIN) / span * 100))


def range_bar(salary_range: SalaryRange, markers: bool = False):
    """Gradient floor-to-ceiling bar on the shared salary scale."""
    left = _scale_percent(salary_range.floor)
    width = _scale_percent(salary_range.ceiling) - left
    children = [
        dmc.Box(
            style={
                "position": "absolute",
                "left": f"{left:.1f}%",
                "width": f"{width:.1f}%",
                "height": "100%",
                "borderRadius": 999,
                "background": GRADIENT,
            }
        )
    ]
    if markers:
        for position, color in ((left, SERIES[1]), (_scale_percent(salary_range.ceiling), PURPLE)):
            children.append(
                dmc.Box(
                    style={
                        "position": "absolute",
                        "left": f"{position:.1f}%",
                        "top": "50%",
                        "width": 12,
                        "height": 12,
                        "borderRadius": "50%",
                        "background": "#fff",
                        "border": f"3px solid {color}",
                        "boxSizing": "border-box",
                        "transform": "translate(-50%, -50%)",
                    }
                )
            )
    return dmc.Box(
        children,
        style={
            "position": "relative",
            "height": 10,
            "borderRadius": 999,
            "background": "var(--mantine-color-gray-2)",
        },
    )


def gradient_bar():
    """Plain full-width gradient bar (KPI envelope card, per approved design)."""
    return dmc.Box(
        style={"height": 10, "borderRadius": 999, "background": GRADIENT}
    )


def _kpi_card(label, value, children):
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Text(
                    label, size="xs", fw=600, c="dimmed",
                    style={"textTransform": "uppercase", "letterSpacing": ".05em"},
                ),
                dmc.Text(value, fw=700, size="28px", className="tabular-nums"),
                *children,
            ],
            gap=4,
        ),
        p="md",
        radius="lg",
        style={"flex": "1 1 200px", "minWidth": 200},
    )


def kpi_strip():
    kpis = loader.kpis()
    avg_range = _avg_range(kpis)
    monthly_values = loader.monthly()["postings"].tolist()
    return dmc.Group(
        [
            _kpi_card(
                "Unique Postings",
                f"{kpis['unique_total']:,}",
                [
                    dmc.Text(f"{kpis['raw_total']:,} raw ingested", size="xs", c="dimmed"),
                    dmc.Sparkline(
                        data=monthly_values,
                        color="brand.6",
                        h=36,
                        w="100%",
                        strokeWidth=2,
                    ),
                ],
            ),
            _kpi_card(
                "Remote Work",
                f"{kpis['remote_pct']:.1%}",
                [
                    dmc.Text(f"{kpis['remote_count']:,} postings", size="xs", c="dimmed"),
                    dmc.Progress(
                        value=kpis["remote_pct"] * 100,
                        color="brand",
                        size="sm",
                        mt="xs",
                    ),
                    dmc.Text("Standardized value", size="xs", c="dimmed"),
                ],
            ),
            _kpi_card(
                "With Salary Data",
                f"{kpis['salary_pct']:.1%}",
                [
                    dmc.Text(
                        f"{kpis['salary_count']:,} of {kpis['unique_total']:,} postings",
                        size="xs", c="dimmed",
                    ),
                    dmc.Progress(
                        value=kpis["salary_pct"] * 100,
                        color=AMBER,
                        size="sm",
                        mt="xs",
                    ),
                    dmc.Text(
                        f"Only {kpis['salary_pct']:.1%} — salary panels cover this subset",
                        size="xs", c=AMBER, fw=600,
                    ),
                ],
            ),
            _kpi_card(
                "Avg Salary Envelope",
                f"{_money_k(avg_range.floor)}–{_money_k(avg_range.ceiling)}",
                [
                    dmc.Text("avg floor → avg ceiling, where reported", size="xs", c="dimmed"),
                    gradient_bar(),
                    dmc.Group(
                        [
                            dmc.Text(
                                f"${avg_range.floor:,.0f} avg floor",
                                size="xs", c="dimmed",
                            ),
                            dmc.Text(
                                f"${avg_range.ceiling:,.0f} avg ceiling",
                                size="xs", c="dimmed",
                            ),
                        ],
                        justify="space-between",
                    ),
                ],
            ),
        ],
        gap="md",
        align="stretch",
        wrap="wrap",
    )


def envelope_card():
    kpis = loader.kpis()
    avg_range = _avg_range(kpis)
    skills = loader.df("skills")
    top_skill = skills.iloc[0]
    top_level = loader.seniority_single().iloc[0]
    floor_pct = f"{_scale_percent(avg_range.floor):.1f}%"
    ceiling_pct = f"{_scale_percent(avg_range.ceiling):.1f}%"
    def endpoint_label(position, text, top):
        return dmc.Text(
            text, fw=700, size="sm", className="tabular-nums",
            style={"position": "absolute", "left": position, "top": top,
                   "transform": "translateX(-50%)", "whiteSpace": "nowrap"},
        )
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Group(
                    [dmc.Text("Salary Envelope", fw=700), provenance_link("overall_salary")],
                    justify="space-between",
                ),
                dmc.Text("One scale for floor and ceiling", size="xs", c="dimmed"),
                # Staggered rows so the two endpoint labels never collide,
                # even in the narrow envelope card.
                dmc.Box(
                    [
                        endpoint_label(floor_pct, f"{_money_k(avg_range.floor)} floor", 0),
                        endpoint_label(
                            ceiling_pct, f"{_money_k(avg_range.ceiling)} ceiling", 18
                        ),
                    ],
                    style={"position": "relative", "height": 38},
                ),
                range_bar(avg_range, markers=True),
                dmc.Group(
                    [
                        dmc.Text(_money_k(SALARY_SCALE_MIN), size="xs", c="dimmed"),
                        dmc.Text(_money_k(SALARY_SCALE_MID), size="xs", c="dimmed"),
                        dmc.Text(_money_k(SALARY_SCALE_MAX), size="xs", c="dimmed"),
                    ],
                    justify="space-between",
                ),
                dmc.Text(
                    "Average salary reported by employers",
                    size="xs", c="dimmed", ta="center",
                ),
                dmc.Divider(),
                dmc.Text("HIGHEST CEILING", size="xs", fw=600, c="dimmed"),
                dmc.Text(
                    f"{top_level['seniority_std']} tops at "
                    f"{_money_k(top_level['avg_salary_max'])}",
                    fw=600, size="sm",
                ),
                dmc.Text("TOP DEMANDED SKILL", size="xs", fw=600, c="dimmed", mt="xs"),
                dmc.Group(
                    [
                        dmc.Avatar(top_skill["skill"][:2].upper(), color="brand", radius="md"),
                        dmc.Text(top_skill["skill"], fw=600),
                        dmc.Text(
                            f"{int(top_skill['job_count']):,} postings",
                            c="dimmed", size="sm", ml="auto", className="tabular-nums",
                        ),
                    ],
                    gap="xs",
                ),
            ],
            gap="sm",
        ),
        p="lg",
        style={"flex": "1 1 300px"},
    )


def _stat(label, value, sub):
    return dmc.Stack(
        [
            dmc.Text(label, size="xs", c="dimmed"),
            dmc.Text(value, fw=700, size="lg", className="tabular-nums"),
            dmc.Text(sub, size="xs", c="dimmed"),
        ],
        gap=0,
    )


def _month_label(date_value) -> str:
    return pd.Timestamp(date_value).strftime("%b %Y")


def peak_reference_dot(records) -> list:
    """ReferenceDot for the peak month in a monthly-records list."""
    peak = max(records, key=lambda row: row["postings"])
    label = f"{int(peak['postings']):,} · {_month_label(peak['date'])}"
    return [{"x": peak["date"], "y": int(peak["postings"]), "label": label,
             "color": "brand.6", "r": 5}]


def trend_card():
    monthly_data = loader.monthly_for_range("all")
    records = monthly_data.to_dict("records")
    peak = monthly_data.loc[monthly_data["postings"].idxmax()]
    first_label = _month_label(monthly_data["date"].iloc[0])
    latest_label = _month_label(monthly_data["date"].iloc[-1])
    stats = dmc.SimpleGrid(
        [
            _stat("Peak Month", _month_label(peak["date"]),
                  f"{int(peak['postings'])} postings"),
            _stat("Latest Month", latest_label,
                  f"{int(monthly_data['postings'].iloc[-1])} postings"),
            _stat("12-Mo Average", f"{int(monthly_data['postings'].tail(12).mean())}",
                  "postings / month"),
            _stat("Coverage", f"{len(monthly_data)} months",
                  f"{first_label} – {latest_label}"),
        ],
        cols={"base": 2, "lg": 4},
        spacing="xs",
        verticalSpacing="xs",
        mt="md",
    )
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Group(
                    [
                        dmc.Group(
                            [dmc.Text("Postings Over Time", fw=700),
                             provenance_link("monthly")],
                            gap="sm",
                        ),
                        dmc.SegmentedControl(
                            id="trend-range",
                            data=[{"label": "1Y", "value": "1y"},
                                  {"label": "3Y", "value": "3y"},
                                  {"label": "All", "value": "all"}],
                            value="all",
                            color="brand",
                            size="xs",
                        ),
                    ],
                    justify="space-between",
                ),
                dmc.AreaChart(
                    id="trend-chart",
                    data=records,
                    dataKey="date",
                    series=[{"name": "postings", "color": "brand.6"}],
                    h=250,
                    withGradient=True,
                    fillOpacity=0.25,
                    curveType="monotone",
                    withDots=False,
                    referenceDots=peak_reference_dot(records),
                ),
                stats,
            ],
            gap="xs",
        ),
        p="lg",
        style={"flex": "2 1 480px"},
    )


def policy_card():
    policy = loader.policy_summary()
    seg_colors = ["brand.6", "gray.5", SERIES[1], "gray.3", "#D9A514", "#F78AC0"]
    donut_data = [
        {"name": r["policy"], "value": int(r["job_count"]), "color": seg_colors[i]}
        for i, (_, r) in enumerate(policy.iterrows())
    ]
    total = policy["job_count"].sum()
    combo_count = policy.loc[
        policy["policy"] == "Combo policies", "job_count"
    ].sum()
    combo_share = combo_count / total if total else 0
    # flex basis gives the bars a definite width inside the centering
    # Group below; without it the Stack shrink-wraps and Progress (flex:1)
    # collapses to zero width.
    bars = dmc.Stack(
        [
            dmc.Group(
                [
                    dmc.Text(r["policy"], size="sm", style={"minWidth": 110}),
                    dmc.Progress(
                        value=r["job_count"] / total * 100,
                        color=seg_colors[i],
                        size="sm",
                        style={"flex": "1 1 80px"},
                    ),
                    dmc.Text(
                        f"{r['job_count'] / total:.1%}",
                        size="sm", className="tabular-nums",
                    ),
                ],
                gap="sm",
            )
            for i, (_, r) in enumerate(policy.iterrows())
        ],
        gap="xs",
        style={"flex": "1 1 220px"},
    )
    donut = dmc.Box(
        [
            dmc.DonutChart(
                data=donut_data,
                size=150,
                thickness=28,
                withTooltip=True,
                tooltipDataSource="segment",
                strokeColor="var(--mantine-color-body)",
            ),
            dmc.Box(
                dmc.Stack(
                    [
                        dmc.Text(f"{int(total):,}", fw=700, size="lg", ta="center"),
                        dmc.Text("postings", size="xs", c="dimmed", ta="center"),
                    ],
                    gap=0,
                ),
                style={
                    "position": "absolute",
                    "top": 0, "left": 0, "right": 0, "bottom": 0,
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                    "pointerEvents": "none",
                },
            ),
        ],
        style={"position": "relative", "width": 150, "height": 150, "flex": "none"},
    )
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Group(
                    [dmc.Text("Remote Work Policy", fw=700), provenance_link("policy")],
                    justify="space-between",
                ),
                dmc.Text(
                    "Standardized values; "
                    f"{combo_share:.0%} of postings carry combo policies.",
                    size="xs", c="dimmed",
                ),
                dmc.Group(
                    [donut, bars],
                    gap="lg",
                    align="center",
                    wrap="wrap",
                ),
            ],
            gap="sm",
        ),
        p="lg",
        style={"flex": "1.4 1 380px"},
    )


def _bar_row(label, value, max_value):
    return dmc.Group(
        [
            dmc.Text(label, size="sm", style={"minWidth": 92}),
            dmc.Progress(
                value=value / max_value * 100 if max_value else 0,
                color="brand",
                size="sm",
                style={"flex": "1 1 80px"},
            ),
            dmc.Text(f"{int(value):,}", size="sm", c="dimmed",
                     className="tabular-nums", ta="right"),
        ],
        gap="xs",
    )


def skills_card():
    skills = loader.df("skills").head(8)
    top_skill_count = int(skills.iloc[0]["job_count"])
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Group(
                    [dmc.Text("Most Demanded Skills", fw=700), provenance_link("skills")],
                    justify="space-between",
                    wrap="nowrap",
                ),
                dmc.Text("Top 8 by postings", size="xs", c="dimmed"),
                *[_bar_row(r["skill"], int(r["job_count"]), top_skill_count)
                  for _, r in skills.iterrows()],
                dmc.Anchor(
                    dmc.Button("View all →", variant="light", color="brand", size="compact-xs"),
                    href="/skills",
                ),
            ],
            gap="sm",
        ),
        p="lg",
        style={"flex": "1 1 260px"},
    )


def companies_watchlist():
    companies = loader.df("companies").head(8)
    rows = [
        dmc.Group(
            [
                dmc.Avatar(name[:2].upper(), color="brand", variant="light", radius="md"),
                dmc.Text(name, size="sm", fw=600, style={"flex": 1}),
                dmc.Text(f"{int(cnt):,} postings", size="sm", c="dimmed",
                         className="tabular-nums"),
            ],
            gap="xs",
            wrap="nowrap",
        )
        for name, cnt in companies[["company", "job_count"]].itertuples(index=False)
    ]
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Group(
                    [
                        dmc.Group(
                            [dmc.Text("Top Companies", fw=700),
                             provenance_link("companies")],
                            gap="sm",
                        ),
                        dmc.Anchor(
                            dmc.Button("View all →", variant="light", color="brand",
                                       size="compact-xs"),
                            href="/companies",
                        ),
                    ],
                    justify="space-between",
                ),
                dmc.Text("By postings", size="xs", c="dimmed"),
                dmc.Stack(rows, gap="xs"),
            ],
            gap="sm",
        ),
        p="lg",
        style={"flex": "1 1 260px"},
    )


def seniority_card():
    seniority = loader.seniority_single()
    row_style = {
        "display": "grid",
        "gridTemplateColumns": "minmax(54px, 88px) minmax(56px, 1fr) minmax(88px, 118px)",
        "alignItems": "center",
        "columnGap": 8,
    }

    def _row(name_cell, bar, value_cell):
        return dmc.Box([name_cell, bar, value_cell], style=row_style)

    rows = []
    for _, r in seniority.iterrows():
        label = r["seniority_std"]
        if label == "Intern":
            # Tiny sample: flag it in the label itself (single warning).
            label = "Intern (tiny sample)"
        salary_range = SalaryRange(r["avg_salary_min"], r["avg_salary_max"])
        rows.append(
            _row(
                dmc.Text(label, size="sm"),
                range_bar(salary_range),
                dmc.Text(
                    f"{_money_k(salary_range.floor)} – {_money_k(salary_range.ceiling)}",
                    size="sm", c="dimmed", className="tabular-nums",
                    style={"textAlign": "right"},
                ),
            )
        )
    axis = _row(
        dmc.Box(),
        dmc.Group(
            [
                dmc.Text(_money_k(SALARY_SCALE_MIN), size="xs", c="dimmed"),
                dmc.Text(_money_k(SALARY_SCALE_MID), size="xs", c="dimmed"),
                dmc.Text(_money_k(SALARY_SCALE_MAX), size="xs", c="dimmed"),
            ],
            justify="space-between",
        ),
        dmc.Box(),
    )
    return dmc.Paper(
        dmc.Stack(
            [
                dmc.Group(
                    [dmc.Text("Salary by Seniority", fw=700),
                     provenance_link("seniority")],
                    justify="space-between",
                ),
                dmc.Text(
                    "Average floor → ceiling per level, sorted by ceiling "
                    f"({_money_k(SALARY_SCALE_MIN)}–{_money_k(SALARY_SCALE_MAX)} scale).",
                    size="xs", c="dimmed",
                ),
                *rows,
                axis,
            ],
            gap="xs",
        ),
        p="lg",
    )


def layout():
    return dmc.Stack(
        [
            kpi_strip(),
            dmc.Group([trend_card(), envelope_card()],
                      gap="md", align="stretch", wrap="wrap"),
            dmc.Group([policy_card(), skills_card(), companies_watchlist()],
                      gap="md", align="stretch", wrap="wrap"),
            seniority_card(),
        ],
        gap="md",
    )
