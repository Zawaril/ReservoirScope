import streamlit as st
import pandas as pd
import plotly.express as px
from pymongo import MongoClient


EXPORT_COLOR = "#E7A6B2"
IMPORT_COLOR = "#AFCFD0"

GRID_COLOR = "#EADFD8"
TEXT_COLOR = "#5C4638"
BACKGROUND_COLOR = "#FFF7F2"


st.title("Electricity Transmission")

st.caption(
    "Explore cross-border electricity transmission between "
    "the Norwegian NO2 bidding zone and the Netherlands."
)


# Connect to MongoDB

client = MongoClient(
    st.secrets["MONGODB_URI"]
)

db = client[
    "reservoirscope"
]

collection = db[
    "entsoe_flows"
]


# Load ENTSO-E data

records = list(
    collection.find(
        {},
        {
            "_id": 0
        }
    )
)

transmission_df = pd.DataFrame(
    records
)


if transmission_df.empty:

    st.warning(
        "No electricity transmission data is currently available."
    )

    st.stop()


# Prepare data

transmission_df[
    "timestamp"
] = pd.to_datetime(
    transmission_df[
        "timestamp"
    ]
)


transmission_df[
    "year"
] = (
    transmission_df[
        "timestamp"
    ]
    .dt.year
)


transmission_df[
    "month"
] = (
    transmission_df[
        "timestamp"
    ]
    .dt.month
)


# Controls

st.subheader(
    "Transmission settings"
)


control_col1, control_col2 = st.columns(
    2
)


with control_col1:

    selected_connection = st.selectbox(
        "Connection",
        [
            "NO2 ↔ Netherlands"
        ]
    )


year_options = sorted(
    transmission_df[
        "year"
    ]
    .dropna()
    .unique()
)


default_year_index = (
    year_options.index(
        2025
    )
    if 2025 in year_options
    else 0
)


with control_col2:

    selected_year = st.selectbox(
        "Year",
        year_options,
        index=default_year_index
    )


yearly_df = (
    transmission_df[
        transmission_df[
            "year"
        ]
        == selected_year
    ]
    .copy()
)


# Yearly totals

yearly_totals = (
    yearly_df
    .groupby(
        "direction",
        as_index=False
    )[
        "quantity_mw"
    ]
    .sum()
)


yearly_totals[
    "total_mwh"
] = (
    yearly_totals[
        "quantity_mw"
    ]
    * 0.25
)


# Monthly controls

month_names = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December"
}


available_month_numbers = sorted(
    yearly_df[
        "month"
    ]
    .dropna()
    .unique()
)


available_month_names = [
    month_names[
        month_number
    ]
    for month_number
    in available_month_numbers
]


selected_months = st.pills(
    "Months",
    available_month_names,
    selection_mode="multi"
)


if not selected_months:

    selected_months = [
        available_month_names[
            0
        ]
    ]


selected_month_numbers = [
    month_number
    for (
        month_number,
        month_name
    )
    in month_names.items()
    if month_name
    in selected_months
]


monthly_df = (
    yearly_df[
        yearly_df[
            "month"
        ]
        .isin(
            selected_month_numbers
        )
    ]
    .sort_values(
        "timestamp"
    )
)


# Summary metrics

if not yearly_totals.empty:

    total_export = (
        yearly_totals.loc[
            yearly_totals[
                "direction"
            ]
            == "export",
            "total_mwh"
        ]
        .sum()
    )


    total_import = (
        yearly_totals.loc[
            yearly_totals[
                "direction"
            ]
            == "import",
            "total_mwh"
        ]
        .sum()
    )


    total_flow = (
        total_export
        + total_import
    )


    metric_col1, metric_col2, metric_col3 = (
        st.columns(
            3
        )
    )


    metric_col1.metric(
        "Export",
        f"{total_export:,.0f} MWh"
    )


    metric_col2.metric(
        "Import",
        f"{total_import:,.0f} MWh"
    )


    metric_col3.metric(
        "Total flow",
        f"{total_flow:,.0f} MWh"
    )


# Charts

chart_col1, chart_col2 = st.columns(
    2
)


with chart_col1:

    st.subheader(
        "Yearly electricity flow"
    )


    if not yearly_totals.empty:

        fig_pie = px.pie(
            yearly_totals,
            names="direction",
            values="total_mwh",
            title=(
                f"{selected_connection} "
                f"· {selected_year}"
            ),
            color="direction",
            color_discrete_map={
                "export":
                    EXPORT_COLOR,

                "import":
                    IMPORT_COLOR
            }
        )


        fig_pie.update_traces(
            textinfo=
                "percent+label",

            marker=dict(
                line=dict(
                    color=
                        BACKGROUND_COLOR,

                    width=
                        2
                )
            ),

            hovertemplate=(
                "<b>%{label}</b>"
                "<br>Total energy: %{value:,.0f} MWh"
                "<br>Share: %{percent}"
                "<extra></extra>"
            )
        )


        fig_pie.update_layout(
            height=500,
            paper_bgcolor=
                BACKGROUND_COLOR,

            plot_bgcolor=
                BACKGROUND_COLOR,

            font=dict(
                color=
                    TEXT_COLOR
            ),

            margin=dict(
                l=20,
                r=20,
                t=70,
                b=20
            ),

            showlegend=False
        )


        st.plotly_chart(
            fig_pie,
            use_container_width=True,
            config={
                "displaylogo":
                    False
            }
        )


    else:

        st.warning(
            "No data available for the selected year."
        )


with chart_col2:

    st.subheader(
        "Monthly electricity flow"
    )


    if not monthly_df.empty:

        fig_line = px.line(
            monthly_df,
            x="timestamp",
            y="quantity_mw",
            color="direction",
            title=(
                f"{selected_connection}"
            ),
            color_discrete_map={
                "export":
                    EXPORT_COLOR,

                "import":
                    IMPORT_COLOR
            }
        )


        fig_line.update_traces(
            mode="lines",
            line=dict(
                width=2.5
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Flow: %{y:.2f} MW"
                "<br>Direction: %{fullData.name}"
                "<extra></extra>"
            )
        )


        fig_line.update_layout(
            xaxis_title=None,
            yaxis_title="Physical flow (MW)",
            hovermode="x unified",
            height=500,

            paper_bgcolor=
                BACKGROUND_COLOR,

            plot_bgcolor=
                BACKGROUND_COLOR,

            font=dict(
                color=
                    TEXT_COLOR
            ),

            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),

            margin=dict(
                l=40,
                r=20,
                t=70,
                b=35
            )
        )


        fig_line.update_xaxes(
            showgrid=False,
            zeroline=False
        )


        fig_line.update_yaxes(
            gridcolor=
                GRID_COLOR,

            zeroline=False
        )


        st.plotly_chart(
            fig_line,
            use_container_width=True,
            config={
                "displaylogo":
                    False
            }
        )


    else:

        st.warning(
            "No data available for the selected month."
        )


# Data source documentation

with st.expander(
    "About the data source"
):

    st.write(
        """
        Cross-border physical-flow data are obtained from the
        ENTSO-E Transparency Platform.

        The analysis focuses on electricity exchanged between
        the Norwegian NO2 bidding zone and the Netherlands.

        Both import and export directions are included.

        ENTSO-E observations are reported at 15-minute intervals.
        Yearly energy values are therefore calculated by multiplying
        the physical-flow values in MW by 0.25 hours to obtain MWh.

        The data are processed using Spark and stored in Cassandra.
        The relevant dataset is then transferred to MongoDB for use
        in the Streamlit application.

        The yearly chart shows the share of total imported and
        exported electricity, while the monthly chart shows the
        physical electricity flow over time in MW.
        """
    )