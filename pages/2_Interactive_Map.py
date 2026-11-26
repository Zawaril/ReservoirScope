import streamlit as st
import geopandas as gpd
import plotly.express as px

import pandas as pd
from pathlib import Path


st.title("Norwegian Reservoirs")

st.caption(
    "Click an area on the map to reuse the same region "
    "across the ReservoirScope analysis and forecasting pages."
)


@st.cache_data
def load_geojson(path):
    """
    Load a GeoJSON file and convert it to WGS84
    for use with Plotly maps.
    """

    gdf = gpd.read_file(path)

    if gdf.crs is not None:
        gdf = gdf.to_crs(4326)

    return gdf


@st.cache_data
def load_saved_no3_weather():
    """
    Load the saved monthly NO3 ERA5 weather files.
    """

    files = sorted(
        Path("data").glob(
            "no3_weather_2024_*.parquet"
        )
    )

    if not files:
        return pd.DataFrame()

    frames = [
        pd.read_parquet(file)
        for file in files
    ]

    weather_df = pd.concat(
        frames,
        ignore_index=True
    )

    weather_df["time"] = pd.to_datetime(
        weather_df["time"]
    )

    return weather_df


AREA_COLORS = {
    "NO1": "#E7A6B2",
    "NO2": "#F3C7A6",
    "NO3": "#F7D7B5",
    "NO4": "#C8D8C0",
    "NO5": "#C7D9E8",
}

TEMPERATURE_SCALE = [
    [0.0, "#C7D9E8"],
    [0.5, "#FFF1D6"],
    [1.0, "#E7A6B2"],
]

PRECIPITATION_SCALE = [
    [0.0, "#FFF7F2"],
    [0.5, "#C7D9E8"],
    [1.0, "#8FB8BC"],
]


map_panel, controls = st.columns(
    [2, 1],
    gap="large"
)


with controls:

    st.subheader(
        "Map settings"
    )

    area_type = st.radio(
        "Area type",
        [
            "Electricity areas",
            "Water regions"
        ]
    )

    color_mode = st.radio(
        "Colour by",
        [
            "Area category",
            "Temperature",
            "Precipitation"
        ]
    )

    weather_property = None
    start_date = None
    end_date = None

    if color_mode in [
        "Temperature",
        "Precipitation"
    ]:

        weather_property = color_mode

        st.caption(
            "Saved ERA5 weather observations are "
            "currently available for NO3."
        )

        date_col1, date_col2 = st.columns(
            2
        )

        with date_col1:

            start_date = st.date_input(
                "From",
                value=pd.to_datetime(
                    "2024-01-01"
                ),
                min_value=pd.to_datetime(
                    "2024-01-01"
                ),
                max_value=pd.to_datetime(
                    "2024-12-31"
                ),
                key="map_weather_start"
            )

        with date_col2:

            end_date = st.date_input(
                "Through",
                value=pd.to_datetime(
                    "2024-12-31"
                ),
                min_value=pd.to_datetime(
                    "2024-01-01"
                ),
                max_value=pd.to_datetime(
                    "2024-12-31"
                ),
                key="map_weather_end"
            )

        st.session_state[
            "map_start_date"
        ] = start_date

        st.session_state[
            "map_end_date"
        ] = end_date

        if start_date > end_date:

            st.error(
                "Start date must be before or equal "
                "to end date."
            )

            st.stop()


if area_type == "Electricity areas":

    gdf = load_geojson(
        "data/shapefiles/"
        "elspotomraader.geojson"
    )

    id_column = "ElSpotOmr"
    label_column = "ElSpotOmr"
    expected_type = "EL"

else:

    gdf = load_geojson(
        "data/shapefiles/"
        "nve_regions.geojson"
    )

    id_column = "REGION"
    label_column = "REGIONNAVN"
    expected_type = "VASS"


if color_mode == "Area category":

    color_column = id_column

else:

    gdf["weather_value"] = None

    saved_weather = (
        load_saved_no3_weather()
    )

    if (
        area_type == "Electricity areas"
        and not saved_weather.empty
    ):

        filtered_weather = (
            saved_weather.copy()
        )

        if start_date is not None:

            filtered_weather = (
                filtered_weather[
                    filtered_weather[
                        "time"
                    ].dt.date
                    >= start_date
                ]
            )

        if end_date is not None:

            filtered_weather = (
                filtered_weather[
                    filtered_weather[
                        "time"
                    ].dt.date
                    <= end_date
                ]
            )

        if not filtered_weather.empty:

            if (
                weather_property
                == "Temperature"
            ):

                no3_value = (
                    filtered_weather[
                        "temperature_2m"
                    ]
                    .mean()
                )

            else:

                no3_value = (
                    filtered_weather[
                        "precipitation"
                    ]
                    .mean()
                )

            gdf.loc[
                gdf[id_column] == "NO3",
                "weather_value"
            ] = no3_value

    color_column = "weather_value"


geojson = (
    gdf.__geo_interface__
)


if color_mode == "Area category":

    if area_type == "Electricity areas":

        fig = px.choropleth_map(
            gdf,
            geojson=geojson,
            locations=id_column,
            featureidkey=(
                f"properties."
                f"{id_column}"
            ),
            color=color_column,
            hover_name=label_column,
            color_discrete_map=(
                AREA_COLORS
            ),
            center={
                "lat": 64.5,
                "lon": 11.0
            },
            zoom=3.4,
            opacity=0.82,
            map_style="carto-positron"
        )

    else:

        fig = px.choropleth_map(
            gdf,
            geojson=geojson,
            locations=id_column,
            featureidkey=(
                f"properties."
                f"{id_column}"
            ),
            color=color_column,
            hover_name=label_column,
            color_discrete_sequence=(
                list(
                    AREA_COLORS.values()
                )
            ),
            center={
                "lat": 64.5,
                "lon": 11.0
            },
            zoom=3.4,
            opacity=0.82,
            map_style="carto-positron"
        )


elif weather_property == "Temperature":

    fig = px.choropleth_map(
        gdf,
        geojson=geojson,
        locations=id_column,
        featureidkey=(
            f"properties."
            f"{id_column}"
        ),
        color="weather_value",
        hover_name=label_column,
        hover_data={
            "weather_value": ":.2f"
        },
        labels={
            "weather_value":
                "Mean temperature (°C)"
        },
        center={
            "lat": 64.5,
            "lon": 11.0
        },
        zoom=3.4,
        opacity=0.75,
        map_style="carto-positron",
        color_continuous_scale=(
            TEMPERATURE_SCALE
        )
    )


else:

    fig = px.choropleth_map(
        gdf,
        geojson=geojson,
        locations=id_column,
        featureidkey=(
            f"properties."
            f"{id_column}"
        ),
        color="weather_value",
        hover_name=label_column,
        hover_data={
            "weather_value": ":.2f"
        },
        labels={
            "weather_value":
                "Mean precipitation (mm/hour)"
        },
        center={
            "lat": 64.5,
            "lon": 11.0
        },
        zoom=3.4,
        opacity=0.75,
        map_style="carto-positron",
        color_continuous_scale=(
            PRECIPITATION_SCALE
        )
    )


current_selected_area = (
    st.session_state.get(
        "selected_area"
    )
)

current_selected_type = (
    st.session_state.get(
        "selected_area_type"
    )
)


if (
    current_selected_area
    is not None
    and current_selected_type
    == expected_type
    and current_selected_area
    in gdf[id_column].values
):

    selected_gdf = gdf[
        gdf[id_column]
        == current_selected_area
    ]

    selected_geojson = (
        selected_gdf
        .__geo_interface__
    )

    highlight = px.choropleth_map(
        selected_gdf,
        geojson=selected_geojson,
        locations=id_column,
        featureidkey=(
            f"properties."
            f"{id_column}"
        ),
        color_discrete_sequence=[
            "rgba(0,0,0,0)"
        ],
        center={
            "lat": 64.5,
            "lon": 11.0
        },
        zoom=3.4
    )

    for trace in highlight.data:

        trace.update(
            showscale=False,
            marker_line_width=4,
            marker_line_color="#C96B7C",
            marker_opacity=0
        )

        fig.add_trace(
            trace
        )


fig.update_layout(
    margin={
        "r": 0,
        "t": 10,
        "l": 0,
        "b": 0
    },
    height=680
)


with map_panel:

    event = st.plotly_chart(
        fig,
        use_container_width=True,
        on_select="rerun",
        selection_mode="points",
        key="region_map"
    )


selected_area = None


if (
    event
    and event.selection
    and event.selection.points
):

    point = (
        event.selection.points[
            0
        ]
    )

    selected_area = (
        point.get(
            "location"
        )
    )


if selected_area is not None:

    st.session_state[
        "selected_area_type"
    ] = expected_type

    st.session_state[
        "selected_area"
    ] = selected_area


with controls:

    st.divider()

    selected_area = (
        st.session_state.get(
            "selected_area"
        )
    )

    selected_type = (
        st.session_state.get(
            "selected_area_type"
        )
    )

    if selected_area is not None:

        st.subheader(
            str(
                selected_area
            )
        )

        if selected_type == "EL":

            st.caption(
                "Electricity price area"
            )

        elif selected_type == "VASS":

            st.caption(
                "Water region"
            )

        else:

            st.caption(
                "Selected region"
            )

        if color_mode in [
            "Temperature",
            "Precipitation"
        ]:

            if (
                "weather_value"
                in gdf.columns
                and selected_area
                in gdf[id_column].values
            ):

                selected_value = (
                    gdf.loc[
                        gdf[id_column]
                        == selected_area,
                        "weather_value"
                    ]
                    .iloc[0]
                )

                if pd.notna(
                    selected_value
                ):

                    if (
                        weather_property
                        == "Temperature"
                    ):

                        st.metric(
                            "Mean temperature",
                            f"{selected_value:.1f} °C"
                        )

                    else:

                        st.metric(
                            "Mean precipitation",
                            f"{selected_value:.2f} mm/hour"
                        )

                else:

                    if (
                        weather_property
                        == "Temperature"
                    ):

                        st.metric(
                            "Mean temperature",
                            "No observations"
                        )

                    else:

                        st.metric(
                            "Mean precipitation",
                            "No observations"
                        )

                    st.caption(
                        "Saved weather observations are "
                        "currently available for NO3 only."
                    )

            else:

                st.metric(
                    (
                        "Mean temperature"
                        if weather_property
                        == "Temperature"
                        else "Mean precipitation"
                    ),
                    "No observations"
                )

        st.page_link(
            "pages/8_Forecasting.py",
            label=(
                "Open reservoir forecast"
            ),
            icon="📈"
        )

    else:

        st.info(
            "Select an area on the map "
            "to use it across ReservoirScope."
        )


with controls:

    with st.expander(
        "Current map settings"
    ):

        st.write(
            {
                "Area type":
                    area_type,

                "Colour by":
                    color_mode,

                "Weather property":
                    weather_property,

                "Start date":
                    start_date,

                "End date":
                    end_date,

                "Shared area type":
                    st.session_state.get(
                        "selected_area_type"
                    ),

                "Shared area":
                    st.session_state.get(
                        "selected_area"
                    )
            }
        )