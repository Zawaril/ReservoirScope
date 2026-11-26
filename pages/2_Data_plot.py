import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from nve_api import load_nve_data


PASTEL_COLORS = [
    "#E7A6B2",
    "#F3C7A6",
    "#F7D7B5",
    "#C8D8C0",
    "#C7D9E8",
    "#DCC8E3",
]

GRID_COLOR = "#EADFD8"
TEXT_COLOR = "#5C4638"
BACKGROUND_COLOR = "#FFF7F2"


st.title("Reservoir Visualisation")

st.caption(
    "Explore reservoir measurements across Norwegian "
    "EL, NO, and VASS regions."
)


# Load reservoir data

reservoirs_df = load_nve_data()

reservoirs_df = reservoirs_df.sort_values(
    "date"
)


# Variables available for plotting

measurement_columns = [
    "fill_level",
    "capacity_TWh",
    "stored_energy_TWh",
    "previous_week_fill_level",
    "change_in_fill_level",
]


# Visualisation settings

st.subheader(
    "Visualisation settings"
)


control_col1, control_col2 = st.columns(
    2
)


with control_col1:

    selected_area_type = st.selectbox(
        "Area type",
        [
            "EL",
            "NO",
            "VASS"
        ]
    )


area_type_df = reservoirs_df[
    reservoirs_df[
        "area_type"
    ]
    == selected_area_type
].copy()


area_numbers = sorted(
    int(
        number
    )
    for number in (
        area_type_df[
            "area_number"
        ]
        .dropna()
        .unique()
    )
)


options = [
    "All Columns"
] + measurement_columns


with control_col2:

    selected_column = st.selectbox(
        "Reservoir variable",
        options
    )


st.caption(
    f"Available {selected_area_type} area numbers: "
    f"{', '.join(map(str, area_numbers))}"
)


st.caption(
    "The NVE HentOffentligData endpoint returns the complete public "
    "dataset. The month-range control therefore filters the cached "
    "dataset locally for analysis and visualisation."
)


# Month range

month_options = sorted(
    area_type_df[
        "date"
    ]
    .dt.to_period(
        "M"
    )
    .astype(
        str
    )
    .unique()
)


selected_months = st.select_slider(
    "Month range",
    options=month_options,
    value=(
        month_options[0],
        month_options[-1]
    )
)


start_month, end_month = (
    selected_months
)


month_series = (
    area_type_df[
        "date"
    ]
    .dt.to_period(
        "M"
    )
    .astype(
        str
    )
)


filtered_df = (
    area_type_df[
        (
            month_series
            >= start_month
        )
        &
        (
            month_series
            <= end_month
        )
    ]
    .copy()
)


if filtered_df.empty:

    st.warning(
        "No reservoir data is available "
        "for the selected month range."
    )

    st.stop()


st.caption(
    f"Showing {selected_area_type} areas "
    f"{', '.join(map(str, area_numbers))} "
    f"from {start_month} to {end_month}."
)


# Plotly figure

fig = go.Figure()


# Plot all variables

if selected_column == "All Columns":

    date_mean = (
        filtered_df
        .groupby(
            "date"
        )[
            measurement_columns
        ]
        .mean()
        .sort_index()
    )


    column_min = (
        date_mean.min()
    )


    column_range = (
        date_mean.max()
        - column_min
    )


    normalized_data = (
        (
            date_mean
            - column_min
        )
        / column_range.replace(
            0,
            float(
                "nan"
            )
        )
    )


    constant_columns = (
        column_range[
            column_range
            == 0
        ]
        .index
    )


    normalized_data[
        constant_columns
    ] = 0.5


    plot_order = [
        "capacity_TWh",
        "stored_energy_TWh",
        "previous_week_fill_level",
        "change_in_fill_level",
        "fill_level",
    ]


    for index, column in enumerate(
        plot_order
    ):

        fig.add_trace(
            go.Scatter(
                x=normalized_data.index,
                y=normalized_data[
                    column
                ],
                mode="lines",
                name=column.replace(
                    "_",
                    " "
                ).title(),
                line=dict(
                    color=PASTEL_COLORS[
                        index
                        % len(
                            PASTEL_COLORS
                        )
                    ],
                    width=2.5
                ),
                hovertemplate=(
                    "<b>%{x|%d %b %Y}</b>"
                    "<br>Normalized value: %{y:.3f}"
                    "<extra></extra>"
                )
            )
        )


    fig.update_layout(
        title=(
            "Normalized Reservoir Measurements "
            f"· {selected_area_type}"
        ),
        xaxis_title=None,
        yaxis_title="Normalized value",
        hovermode="x unified",
        height=620
    )


    fig.update_yaxes(
        range=[
            0,
            1
        ]
    )


# Plot one selected variable

else:

    for index, area_number in enumerate(
        area_numbers
    ):

        area_df = (
            filtered_df[
                filtered_df[
                    "area_number"
                ]
                == area_number
            ]
            .copy()
        )


        area_series = (
            area_df
            .groupby(
                "date"
            )[
                selected_column
            ]
            .mean()
            .sort_index()
        )


        if area_series.empty:

            continue


        fig.add_trace(
            go.Scatter(
                x=area_series.index,
                y=area_series.values,
                mode="lines",
                name=(
                    f"Area {area_number}"
                ),
                line=dict(
                    color=PASTEL_COLORS[
                        index
                        % len(
                            PASTEL_COLORS
                        )
                    ],
                    width=2.5
                ),
                hovertemplate=(
                    "<b>%{x|%d %b %Y}</b>"
                    "<br>Value: %{y:.3f}"
                    "<extra></extra>"
                )
            )
        )


    fig.update_layout(
        title=(
            f"{selected_column.replace('_', ' ').title()} "
            f"· {selected_area_type}"
        ),
        xaxis_title=None,
        yaxis_title=(
            selected_column
            .replace(
                "_",
                " "
            )
            .title()
        ),
        hovermode="x unified",
        height=620
    )


# Common chart styling

fig.update_layout(
    paper_bgcolor=BACKGROUND_COLOR,
    plot_bgcolor=BACKGROUND_COLOR,
    font=dict(
        color=TEXT_COLOR
    ),
    legend=dict(
        title_text="Series",
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1
    ),
    margin=dict(
        l=40,
        r=20,
        t=75,
        b=40
    )
)


fig.update_xaxes(
    showgrid=False,
    zeroline=False,
    rangeslider_visible=True
)


fig.update_yaxes(
    gridcolor=GRID_COLOR,
    zeroline=False
)


st.plotly_chart(
    fig,
    use_container_width=True,
    config={
        "displaylogo":
            False
    }
)