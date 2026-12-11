"""Dashboard views for pending LifeLink blood requests."""

import html

import altair as alt
import graphviz
import pandas as pd
import streamlit as st

from compatibility import BLOOD_TYPES
from data_structures import MaxHeap


URGENCY_ORDER = ["Critical", "Urgent", "Routine"]
URGENCY_COLORS = {
    "Critical": "#D6284F",
    "Urgent": "#F59E0B",
    "Routine": "#16A34A",
}
URGENCY_INDICATORS = {
    "Critical": "🔴",
    "Urgent": "🟠",
    "Routine": "🟢",
}


def _request_counts(requests):
    return {
        urgency: sum(
            request.urgency_label == urgency for request in requests
        )
        for urgency in URGENCY_ORDER
    }


def render_kpi_cards(requests):
    counts = _request_counts(requests)
    cards = [
        ("Total Pending Requests", len(requests), "#0F172A"),
        ("Critical Requests", counts["Critical"], URGENCY_COLORS["Critical"]),
        ("Urgent Requests", counts["Urgent"], URGENCY_COLORS["Urgent"]),
        ("Routine Requests", counts["Routine"], URGENCY_COLORS["Routine"]),
    ]
    card_html = "".join(
        (
            '<div class="ll-request-kpi" style="--urgency-color: '
            f'{color}"><div class="ll-request-kpi-label">{html.escape(label)}'
            f'</div><div class="ll-request-kpi-value">{value}</div></div>'
        )
        for label, value, color in cards
    )
    st.markdown(
        f'<div class="ll-request-kpi-grid">{card_html}</div>',
        unsafe_allow_html=True,
    )


def render_urgency_chart(requests):
    st.subheader("Pending Requests by Urgency")
    if not requests:
        st.info("No pending requests to chart.")
        return

    chart_data = pd.DataFrame(
        [
            {"Urgency": urgency, "Requests": count}
            for urgency, count in _request_counts(requests).items()
        ]
    )
    chart_data = chart_data[chart_data["Requests"] > 0]
    chart = (
        alt.Chart(chart_data)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X(
                "Urgency:N",
                sort=URGENCY_ORDER,
                scale=alt.Scale(domain=URGENCY_ORDER),
                axis=alt.Axis(title=None, labelAngle=0),
            ),
            y=alt.Y(
                "Requests:Q",
                title="Number of pending requests",
                scale=alt.Scale(
                    domain=[0, max(1, int(chart_data["Requests"].max()))],
                    nice=True,
                ),
            ),
            color=alt.Color(
                "Urgency:N",
                scale=alt.Scale(
                    domain=URGENCY_ORDER,
                    range=[URGENCY_COLORS[urgency] for urgency in URGENCY_ORDER],
                ),
                legend=None,
            ),
            tooltip=["Urgency:N", "Requests:Q"],
        )
        .properties(height=300)
    )
    st.altair_chart(chart, width="stretch")
    st.caption(
        "Bar height counts pending requests. It does not represent units or priority scores."
    )


def render_urgency_distribution(requests):
    st.subheader("Urgency Distribution")
    if not requests:
        st.info("No pending requests to show in the distribution.")
        return

    counts = _request_counts(requests)
    total = len(requests)
    chart_data = pd.DataFrame(
        [
            {
                "Urgency": urgency,
                "Requests": counts[urgency],
                "Share": counts[urgency] / total,
            }
            for urgency in URGENCY_ORDER
        ]
    )
    chart_data = chart_data[chart_data["Requests"] > 0]
    chart = (
        alt.Chart(chart_data)
        .mark_arc(innerRadius=68)
        .encode(
            theta=alt.Theta("Requests:Q", stack=True),
            color=alt.Color(
                "Urgency:N",
                sort=URGENCY_ORDER,
                scale=alt.Scale(
                    domain=URGENCY_ORDER,
                    range=[URGENCY_COLORS[urgency] for urgency in URGENCY_ORDER],
                ),
                legend=alt.Legend(title=None, orient="bottom"),
            ),
            tooltip=[
                alt.Tooltip("Urgency:N"),
                alt.Tooltip("Requests:Q"),
                alt.Tooltip("Share:Q", format=".1%"),
            ],
        )
        .properties(height=300)
    )
    st.altair_chart(chart, width="stretch")


def _priority_order(priority_heap):
    heap_copy = MaxHeap()
    heap_copy.data = priority_heap.to_list()
    ordered_requests = []
    while not heap_copy.is_empty():
        ordered_requests.append(heap_copy.extract_max())
    return ordered_requests


def render_priority_queue(priority_heap):
    st.subheader("Current Priority Queue (Max-Heap)")
    st.caption(
        "This is the heap's actual binary-tree shape: each parent has priority "
        "at least as high as its children. The root is processed first; ties "
        "favor more units, then the earlier request time."
    )
    heap_items = priority_heap.to_list()
    if not heap_items:
        st.info("No requests are currently in the priority queue.")
        return
    st.markdown("**Heap array (index → request):**")
    st.code(
        "  ".join(
            f"[{index}] {request.request_id}"
            for index, request in enumerate(heap_items)
        ),
        language=None,
    )

    urgency_fills = {
        "Critical": "#fde2e5",
        "Urgent": "#fff0d9",
        "Routine": "#def4e8",
    }
    tree = graphviz.Digraph()
    tree.attr(
        rankdir="TB",
        bgcolor="transparent",
        nodesep="0.3",
        ranksep="0.5",
        margin="0.05",
    )
    tree.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fontname="Arial",
        fontsize="10",
        margin="0.16,0.1",
    )
    tree.attr("edge", color="#94a3b8", penwidth="1.3", arrowsize="0.65")

    for index, request in enumerate(heap_items):
        urgency = request.urgency_label
        tree.node(
            f"request_{index}",
            label=(
                f"[{index}] {request.request_id}\n{request.hospital_name}\n"
                f"{request.blood_type} · {request.units_required} unit(s)\n"
                f"{urgency} | Score {request.urgency_score()}"
            ),
            fillcolor=urgency_fills.get(urgency, "#edf0f4"),
            color=URGENCY_COLORS.get(urgency, "#718096"),
            penwidth="3" if index == 0 else "1.2",
        )
        if index:
            parent_index = (index - 1) // 2
            tree.edge(f"request_{parent_index}", f"request_{index}")

    st.graphviz_chart(tree, width="stretch")

    st.markdown("**Processing order (repeated root extraction):**")
    for position, request in enumerate(_priority_order(priority_heap), start=1):
        st.markdown(
            f"{position}. **{request.request_id}** · {request.hospital_name} · "
            f"{request.urgency_label} · score {request.urgency_score()}"
        )


def render_pending_requests_table(requests):
    st.subheader("Pending Blood Requests")
    if not requests:
        st.info("No pending blood requests to display.")
        return

    request_rows = [
        {
            "Request ID": request.request_id,
            "Hospital": request.hospital_name,
            "Blood Group": request.blood_type,
            "Units Required": request.units_required,
            "Urgency": (
                f"{URGENCY_INDICATORS.get(request.urgency_label, '⚪')} "
                f"{request.urgency_label}"
            ),
            "Priority Score": request.urgency_score(),
            "Status": "Pending",
        }
        for request in requests
    ]
    st.dataframe(
        pd.DataFrame(request_rows),
        width="stretch",
        hide_index=True,
    )


def _blood_type_summary(donors, requests):
    return pd.DataFrame(
        {
            "Blood Type": BLOOD_TYPES,
            "Registered Donors": [
                sum(donor.blood_type == blood_type for donor in donors)
                for blood_type in BLOOD_TYPES
            ],
            "Requested Units": [
                sum(
                    request.units_required
                    for request in requests
                    if request.blood_type == blood_type
                )
                for blood_type in BLOOD_TYPES
            ],
        }
    )


def render_donor_and_demand_analysis(donors, requests):
    st.subheader("Donor and Blood Demand Analysis")
    blood_type_df = _blood_type_summary(donors, requests)

    chart_columns = st.columns(2)
    with chart_columns[0]:
        st.markdown("**Registered Donors by Blood Type**")
        donor_chart = (
            alt.Chart(
                blood_type_df[blood_type_df["Registered Donors"] > 0]
            )
            .mark_bar(color="#2563EB", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X(
                    "Blood Type:N",
                    sort=BLOOD_TYPES,
                    scale=alt.Scale(domain=BLOOD_TYPES),
                    title=None,
                ),
                y=alt.Y(
                    "Registered Donors:Q",
                    title="Number of donors",
                    scale=alt.Scale(
                        domain=[
                            0,
                            max(1, int(blood_type_df["Registered Donors"].max())),
                        ]
                    ),
                ),
                tooltip=["Blood Type:N", "Registered Donors:Q"],
            )
            .properties(height=260)
        )
        st.altair_chart(donor_chart, width="stretch")
    with chart_columns[1]:
        st.markdown("**Pending Demand by Blood Type**")
        demand_chart = (
            alt.Chart(blood_type_df[blood_type_df["Requested Units"] > 0])
            .mark_bar(color="#D6284F", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X(
                    "Blood Type:N",
                    sort=BLOOD_TYPES,
                    scale=alt.Scale(domain=BLOOD_TYPES),
                    title=None,
                ),
                y=alt.Y(
                    "Requested Units:Q",
                    title="Units requested",
                    scale=alt.Scale(
                        domain=[
                            0,
                            max(1, int(blood_type_df["Requested Units"].max())),
                        ]
                    ),
                ),
                tooltip=["Blood Type:N", "Requested Units:Q"],
            )
            .properties(height=260)
        )
        st.altair_chart(demand_chart, width="stretch")
    st.caption(
        "Donor counts and requested units are shown separately. Donor counts do "
        "not account for blood-type compatibility."
    )

    st.markdown("**Donation Activity Over Time**")
    donation_records = [
        {"Date": record.date, "Units": record.units}
        for donor in donors
        for record in donor.history.to_list()
    ]
    if donation_records:
        donation_df = pd.DataFrame(donation_records)
        donation_dates = pd.to_datetime(
            donation_df["Date"],
            errors="coerce",
            utc=True,
        ).dt.tz_convert(None)
        donation_df["Month"] = donation_dates.dt.strftime("%Y-%m")
        monthly_units = (
            donation_df.dropna(subset=["Month"])
            .groupby("Month")["Units"]
            .sum()
            .sort_index()
        )
        if not monthly_units.empty:
            activity = monthly_units.rename("Units donated").reset_index()
            activity_chart = (
                alt.Chart(activity)
                .mark_line(
                    color="#D6284F",
                    point={"filled": True, "fill": "#FFFFFF", "stroke": "#D6284F", "size": 65},
                )
                .encode(
                    x=alt.X(
                        "Month:N",
                        sort=monthly_units.index.tolist(),
                        title="Month",
                    ),
                    y=alt.Y(
                        "Units donated:Q",
                        title="Units donated",
                        scale=alt.Scale(
                            domain=[
                                0,
                                max(1, int(monthly_units.max())),
                            ]
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("Month:N", title="Month"),
                        alt.Tooltip("Units donated:Q"),
                    ],
                )
                .properties(height=260)
            )
            st.altair_chart(activity_chart, width="stretch")
        else:
            st.info("Donation records do not contain valid dates to plot.")
    else:
        st.info("No donation records are available for the activity chart.")

    st.markdown("**Dataset Summary by Blood Type**")
    st.dataframe(blood_type_df, width="stretch", hide_index=True)


def render_request_management_dashboard(requests, priority_heap):
    st.subheader("Pending Request Overview")
    st.caption(
        "Live view of outstanding hospital requests. Counts show requests; "
        "priority scores are used only by the max-heap."
    )

    render_kpi_cards(requests)
    chart_columns = st.columns(2)
    with chart_columns[0]:
        render_urgency_chart(requests)
    with chart_columns[1]:
        render_urgency_distribution(requests)

    if not requests:
        st.info(
            "**No Pending Blood Requests** — All hospital blood requests have been processed."
        )

    st.divider()
    render_priority_queue(priority_heap)
    st.divider()
    render_pending_requests_table(requests)
