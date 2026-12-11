"""Live overview dashboard for LifeLink operations."""

import html

import altair as alt
import pandas as pd
import streamlit as st

from compatibility import BLOOD_TYPES


def _units_donated(donors):
    return sum(
        record.units
        for donor in donors
        for record in donor.history.to_list()
    )


def _render_kpis(donors, requests):
    donation_count = sum(
        donor.history.count_iterative() for donor in donors
    )
    critical_count = sum(
        request.urgency_label == "Critical" for request in requests
    )
    metrics = [
        ("Registered donors", len(donors), "Current donor records", "#2563EB"),
        ("Donation records", donation_count, "Recorded donation events", "#0F172A"),
        ("Units donated", _units_donated(donors), "Across donation history", "#16A34A"),
        ("Pending requests", len(requests), "Waiting for processing", "#D6284F"),
        ("Critical requests", critical_count, "Counted requests, not scores", "#D6284F"),
        (
            "Units requested",
            sum(request.units_required for request in requests),
            "Across pending requests",
            "#F59E0B",
        ),
    ]
    cards = "".join(
        (
            '<div class="ll-kpi" style="--ll-kpi-color: '
            f'{color}"><div class="ll-kpi-label">{html.escape(label)}</div>'
            f'<div class="ll-kpi-value">{value:,}</div>'
            f'<div class="ll-kpi-note">{html.escape(note)}</div></div>'
        )
        for label, value, note, color in metrics
    )
    st.markdown(
        f'<div class="ll-kpi-grid">{cards}</div>',
        unsafe_allow_html=True,
    )


def _render_blood_group_charts(donors, requests):
    summary = pd.DataFrame(
        {
            "Blood type": BLOOD_TYPES,
            "Registered donors": [
                sum(donor.blood_type == blood_type for donor in donors)
                for blood_type in BLOOD_TYPES
            ],
            "Pending demand (units)": [
                sum(
                    request.units_required
                    for request in requests
                    if request.blood_type == blood_type
                )
                for blood_type in BLOOD_TYPES
            ],
        }
    )
    chart_config = {
        "background": "#FFFFFF",
        "view": {"stroke": "#E2E8F0"},
        "axis": {
            "labelColor": "#64748B",
            "titleColor": "#64748B",
            "gridColor": "#E2E8F0",
            "domainColor": "#E2E8F0",
            "tickColor": "#E2E8F0",
        },
    }
    left, right = st.columns(2)
    with left:
        st.markdown("#### Registered donors by blood type")
        donor_data = summary[summary["Registered donors"] > 0]
        chart = (
            alt.Chart(donor_data)
            .mark_bar(color="#2563EB", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X(
                    "Blood type:N",
                    sort=BLOOD_TYPES,
                    scale=alt.Scale(domain=BLOOD_TYPES),
                    title=None,
                ),
                y=alt.Y(
                    "Registered donors:Q",
                    title="Number of donors",
                    scale=alt.Scale(
                        domain=[0, max(1, int(summary["Registered donors"].max()))]
                    ),
                ),
                tooltip=["Blood type:N", "Registered donors:Q"],
            )
            .properties(height=260)
            .configure(**chart_config)
        )
        st.altair_chart(chart, width="stretch")
    with right:
        st.markdown("#### Pending demand by blood type")
        demand_data = summary[summary["Pending demand (units)"] > 0]
        chart = (
            alt.Chart(demand_data)
            .mark_bar(color="#D6284F", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X(
                    "Blood type:N",
                    sort=BLOOD_TYPES,
                    scale=alt.Scale(domain=BLOOD_TYPES),
                    title=None,
                ),
                y=alt.Y(
                    "Pending demand (units):Q",
                    title="Units requested",
                    scale=alt.Scale(
                        domain=[
                            0,
                            max(1, int(summary["Pending demand (units)"].max())),
                        ]
                    ),
                ),
                tooltip=["Blood type:N", "Pending demand (units):Q"],
            )
            .properties(height=260)
            .configure(**chart_config)
        )
        st.altair_chart(chart, width="stretch")
    st.caption(
        "Donor counts and pending units are separate measures. Donor counts "
        "do not account for blood-type compatibility."
    )


def _render_workflow():
    steps = [
        ("1. Register donor", "Save donor details and evaluate the eligibility rule."),
        ("2. Record donation", "Track dated units through the donor's linked list."),
        ("3. Intake request", "Add hospital need and urgency to the live request set."),
        ("4. Process requests", "FIFO follows arrival order; the max-heap follows priority."),
    ]
    content = "".join(
        (
            '<div class="ll-workflow-step"><div class="ll-workflow-title">'
            f'{html.escape(title)}</div><div class="ll-workflow-copy">'
            f'{html.escape(copy)}</div></div>'
        )
        for title, copy in steps
    )
    st.markdown(f'<div class="ll-workflow">{content}</div>', unsafe_allow_html=True)
    st.caption(
        "Insights use the current donor histories and pending hospital requests."
    )


def render_overview_dashboard(donors, requests):
    _render_kpis(donors, requests)
    st.markdown("### Blood group supply and demand")
    _render_blood_group_charts(donors, requests)
    st.divider()
    st.markdown("### How LifeLink works")
    _render_workflow()
