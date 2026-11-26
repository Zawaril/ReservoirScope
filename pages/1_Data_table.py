import streamlit as st
import pandas as pd

from nve_api import load_nve_data


FILL_COLOR = "#E7A6B2"
CAPACITY_COLOR = "#F3C7A6"
STORED_COLOR = "#C7D9E8"
PREVIOUS_COLOR = "#DCC8E3"
CHANGE_COLOR = "#AFCFD0"


st.title("Reservoir Data")

st.caption(
    "Explore the reservoir dataset retrieved directly from "
    "the NVE Magasinstatistikk API."
)


# Load reservoir data

reservoirs_df = load_nve_data()

reservoirs_df = reservoirs_df.sort_values(
    "date"
)


# Data settings

st.subheader(
    "Data settings"
)


area_col, date_col = st.columns(
    2
)


with area_col:

    selected_area_type = st.selectbox(
        "Area type",
        [
            "EL",
            "NO",
            "VASS"
        ]
    )


filtered_df = (
    reservoirs_df[
        reservoirs_df[
            "area_type"
        ]
        == selected_area_type
    ]
    .copy()
)


area_numbers = sorted(
    int(
        number
    )
    for number in (
        filtered_df[
            "area_number"
        ]
        .dropna()
        .unique()
    )
)


min_date = (
    filtered_df[
        "date"
    ]
    .min()
    .date()
)


max_date = (
    filtered_df[
        "date"
    ]
    .max()
    .date()
)


with date_col:

    selected_dates = st.date_input(
        "Date range",
        value=(
            min_date,
            max_date
        ),
        min_value=min_date,
        max_value=max_date
    )


if (
    isinstance(
        selected_dates,
        tuple
    )
    and len(
        selected_dates
    )
    == 2
):

    start_date, end_date = (
        selected_dates
    )

else:

    st.info(
        "Please select both a start date "
        "and an end date."
    )

    st.stop()


date_filtered_df = (
    filtered_df[
        (
            filtered_df[
                "date"
            ]
            .dt.date
            >= start_date
        )
        &
        (
            filtered_df[
                "date"
            ]
            .dt.date
            <= end_date
        )
    ]
    .copy()
)


st.caption(
    f"{selected_area_type} areas: "
    f"{', '.join(map(str, area_numbers))} "
    f"• {start_date} to {end_date}"
)


# Dataset preview

with st.expander(
    "View imported reservoir dataset"
):

    st.caption(
        "The dataset is retrieved directly from the "
        "NVE Magasinstatistikk API after basic preprocessing."
    )

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )


# Reservoir measurements

st.subheader(
    "Reservoir measurements"
)


st.caption(
    "Each row represents one area number. "
    "The sparklines show how reservoir measurements changed "
    "during the selected date range."
)


plot_columns = [
    "fill_level",
    "capacity_TWh",
    "stored_energy_TWh",
    "previous_week_fill_level",
    "change_in_fill_level",
]


display_names = {
    "fill_level":
        "Filling level",

    "capacity_TWh":
        "Capacity (TWh)",

    "stored_energy_TWh":
        "Stored energy (TWh)",

    "previous_week_fill_level":
        "Previous week filling",

    "change_in_fill_level":
        "Change in filling",
}


table_rows = []


for area_number, group in (
    date_filtered_df
    .groupby(
        "area_number"
    )
):

    group = group.sort_values(
        "date"
    )


    row = {
        "Area number":
            int(
                area_number
            )
    }


    for column in plot_columns:

        row[
            display_names[
                column
            ]
        ] = (
            group[
                column
            ]
            .dropna()
            .tolist()
        )


    table_rows.append(
        row
    )


table_data = pd.DataFrame(
    table_rows
)


if table_data.empty:

    st.warning(
        "No reservoir observations were found "
        "for the selected date range."
    )

    st.stop()


# Sparkline limits

capacity_max = (
    date_filtered_df[
        "capacity_TWh"
    ]
    .max()
)


stored_energy_max = (
    date_filtered_df[
        "stored_energy_TWh"
    ]
    .max()
)


change_min = (
    date_filtered_df[
        "change_in_fill_level"
    ]
    .min()
)


change_max = (
    date_filtered_df[
        "change_in_fill_level"
    ]
    .max()
)


capacity_max = (
    float(
        capacity_max
    )
    if pd.notna(
        capacity_max
    )
    else 1.0
)


stored_energy_max = (
    float(
        stored_energy_max
    )
    if pd.notna(
        stored_energy_max
    )
    else 1.0
)


change_min = (
    float(
        change_min
    )
    if pd.notna(
        change_min
    )
    else -1.0
)


change_max = (
    float(
        change_max
    )
    if pd.notna(
        change_max
    )
    else 1.0
)


if change_min == change_max:

    change_min -= 0.1

    change_max += 0.1


# Sparkline columns

column_config = {
    "Area number":
        st.column_config.NumberColumn(
            "Area",
            width="small"
        ),

    "Filling level":
        st.column_config.LineChartColumn(
            "Filling level",
            y_min=0,
            y_max=1,
            color=FILL_COLOR
        ),

    "Capacity (TWh)":
        st.column_config.LineChartColumn(
            "Capacity (TWh)",
            y_min=0,
            y_max=max(
                capacity_max
                * 1.1,
                1.0
            ),
            color=CAPACITY_COLOR
        ),

    "Stored energy (TWh)":
        st.column_config.LineChartColumn(
            "Stored energy (TWh)",
            y_min=0,
            y_max=max(
                stored_energy_max
                * 1.1,
                1.0
            ),
            color=STORED_COLOR
        ),

    "Previous week filling":
        st.column_config.LineChartColumn(
            "Previous week filling",
            y_min=0,
            y_max=1,
            color=PREVIOUS_COLOR
        ),

    "Change in filling":
        st.column_config.LineChartColumn(
            "Change in filling",
            y_min=change_min,
            y_max=change_max,
            color=CHANGE_COLOR
        ),
}


st.dataframe(
    table_data,
    column_config=column_config,
    hide_index=True,
    use_container_width=True
)