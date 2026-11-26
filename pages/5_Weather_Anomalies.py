import streamlit as st
import pandas as pd
import numpy as np
import json
import requests
import time

import plotly.graph_objects as go

from scipy.fft import dct, idct
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler


TEMPERATURE_COLOR = "#E7A6B2"
PRECIPITATION_COLOR = "#AFCFD0"
UPPER_BOUNDARY_COLOR = "#C8D8C0"
LOWER_BOUNDARY_COLOR = "#DCC8E3"
ANOMALY_COLOR = "#D98C8C"

GRID_COLOR = "#EADFD8"
TEXT_COLOR = "#5C4638"
BACKGROUND_COLOR = "#FFF7F2"


# Load sampled coordinates

with open(
    "data/elspot_coordinates.json",
    "r",
    encoding="utf-8"
) as file:
    elspot_coordinates = json.load(file)


with open(
    "data/weather_region_coordinates.json",
    "r",
    encoding="utf-8"
) as file:
    weather_region_coordinates = json.load(file)


@st.cache_data(show_spinner=False)
def download_weather_summary(
    coordinates,
    start_date,
    end_date,
    batch_size=100,
    max_retries=6
):
    """
    Download ERA5 weather data from Open-Meteo and return
    hourly averages across all selected locations.
    """

    url = "https://archive-api.open-meteo.com/v1/archive"

    batch_summaries = []

    for start in range(
        0,
        len(coordinates),
        batch_size
    ):

        batch = coordinates[
            start:start + batch_size
        ]

        longitudes = [
            coordinate[0]
            for coordinate in batch
        ]

        latitudes = [
            coordinate[1]
            for coordinate in batch
        ]

        params = {
            "latitude": ",".join(
                map(
                    str,
                    latitudes
                )
            ),
            "longitude": ",".join(
                map(
                    str,
                    longitudes
                )
            ),
            "start_date": start_date,
            "end_date": end_date,
            "hourly": [
                "temperature_2m",
                "precipitation"
            ],
            "models": "era5",
            "timezone": "UTC"
        }

        for attempt in range(
            max_retries
        ):

            response = requests.get(
                url,
                params=params,
                timeout=120
            )

            if response.status_code == 429:

                wait_seconds = (
                    5 * (attempt + 1)
                )

                time.sleep(
                    wait_seconds
                )

                continue

            response.raise_for_status()

            break

        else:

            raise RuntimeError(
                "Open-Meteo rate limit persisted "
                "after retries."
            )

        result = response.json()

        if isinstance(
            result,
            dict
        ):
            result = [result]

        batch_frames = []

        for location_result in result:

            hourly = location_result[
                "hourly"
            ]

            location_df = pd.DataFrame(
                {
                    "time": pd.to_datetime(
                        hourly[
                            "time"
                        ]
                    ),
                    "temperature_2m":
                        hourly[
                            "temperature_2m"
                        ],
                    "precipitation":
                        hourly[
                            "precipitation"
                        ]
                }
            )

            batch_frames.append(
                location_df
            )

        batch_df = pd.concat(
            batch_frames,
            ignore_index=True
        )

        batch_summary = (
            batch_df
            .groupby(
                "time",
                as_index=False
            )
            .agg(
                temperature_2m=(
                    "temperature_2m",
                    "mean"
                ),
                precipitation=(
                    "precipitation",
                    "mean"
                ),
                location_count=(
                    "precipitation",
                    "count"
                )
            )
        )

        batch_summaries.append(
            batch_summary
        )

    combined = pd.concat(
        batch_summaries,
        ignore_index=True
    )

    combined[
        "temperature_sum"
    ] = (
        combined[
            "temperature_2m"
        ]
        * combined[
            "location_count"
        ]
    )

    combined[
        "precipitation_sum"
    ] = (
        combined[
            "precipitation"
        ]
        * combined[
            "location_count"
        ]
    )

    weather_summary = (
        combined
        .groupby(
            "time",
            as_index=False
        )
        .agg(
            temperature_sum=(
                "temperature_sum",
                "sum"
            ),
            precipitation_sum=(
                "precipitation_sum",
                "sum"
            ),
            location_count=(
                "location_count",
                "sum"
            )
        )
    )

    weather_summary[
        "temperature_2m"
    ] = (
        weather_summary[
            "temperature_sum"
        ]
        / weather_summary[
            "location_count"
        ]
    )

    weather_summary[
        "precipitation"
    ] = (
        weather_summary[
            "precipitation_sum"
        ]
        / weather_summary[
            "location_count"
        ]
    )

    return weather_summary[
        [
            "time",
            "temperature_2m",
            "precipitation"
        ]
    ]


st.title(
    "Weather Outliers and Anomalies"
)

st.caption(
    "Analyse temperature and precipitation using "
    "DCT-based SATV/SPC and Local Outlier Factor."
)


# Weather settings

st.subheader(
    "Weather settings"
)


setting_col1, setting_col2, setting_col3 = (
    st.columns(
        3
    )
)


with setting_col1:

    area_type = st.selectbox(
        "Area type",
        [
            "EL",
            "NO",
            "VASS"
        ]
    )


if area_type == "EL":

    with setting_col2:

        area_number = st.selectbox(
            "Area",
            [
                "NO1",
                "NO2",
                "NO3",
                "NO4",
                "NO5"
            ]
        )

    region_identifier = (
        area_number
    )

    selected_coordinates = (
        elspot_coordinates[
            area_number
        ]
    )


elif area_type == "VASS":

    with setting_col2:

        vass_number = st.selectbox(
            "Area",
            [
                1,
                2,
                3
            ]
        )

    vass_weather_map = {
        1: "East",
        2: "West",
        3: "North"
    }

    region_identifier = (
        vass_weather_map[
            vass_number
        ]
    )

    selected_coordinates = (
        weather_region_coordinates[
            region_identifier
        ]
    )


else:

    with setting_col2:

        st.selectbox(
            "Area",
            [
                "Norway"
            ],
            disabled=True
        )

    region_identifier = (
        "Norway"
    )

    selected_coordinates = []

    for coordinates in (
        weather_region_coordinates.values()
    ):

        selected_coordinates.extend(
            coordinates[:100]
        )


with setting_col3:

    weather_property = st.selectbox(
        "Weather property",
        [
            "Temperature",
            "Precipitation"
        ],
        index=0
    )


date_col1, date_col2 = st.columns(
    2
)


with date_col1:

    start_date = st.date_input(
        "Start date",
        value=pd.to_datetime(
            "2024-01-01"
        )
    )


with date_col2:

    end_date = st.date_input(
        "End date",
        value=pd.to_datetime(
            "2024-01-07"
        )
    )


if start_date > end_date:

    st.error(
        "Start date must be before or equal to end date."
    )

    st.stop()


if weather_property == "Temperature":

    analysis_column = (
        "temperature_2m"
    )

    y_label = (
        "Temperature (°C)"
    )

    series_color = (
        TEMPERATURE_COLOR
    )

else:

    analysis_column = (
        "precipitation"
    )

    y_label = (
        "Precipitation (mm)"
    )

    series_color = (
        PRECIPITATION_COLOR
    )


download_weather = st.button(
    "Load weather data",
    type="primary"
)


if not download_weather:

    st.info(
        "Choose an area, weather property, and date interval, "
        "then load the weather observations."
    )

    st.stop()


with st.spinner(
    f"Loading ERA5 weather data for "
    f"{region_identifier}..."
):

    try:

        weather_df = (
            download_weather_summary(
                coordinates=selected_coordinates,
                start_date=start_date.strftime(
                    "%Y-%m-%d"
                ),
                end_date=end_date.strftime(
                    "%Y-%m-%d"
                ),
                batch_size=100
            )
        )

    except Exception as error:

        st.error(
            "Weather data could not be loaded: "
            f"{error}"
        )

        st.stop()


weather_df[
    "time"
] = pd.to_datetime(
    weather_df[
        "time"
    ]
)


st.success(
    f"{len(weather_df)} hourly observations loaded "
    f"for {region_identifier}."
)


hourly_avg = (
    weather_df
    .groupby(
        "time",
        as_index=False
    )[
        analysis_column
    ]
    .mean()
    .sort_values(
        "time"
    )
)


spc_tab, lof_tab = st.tabs(
    [
        "SATV / SPC",
        "LOF"
    ]
)


# SATV / SPC

with spc_tab:

    st.subheader(
        f"{weather_property} · SATV and Robust SPC"
    )

    st.caption(
        "DCT filtering estimates the lower-frequency baseline. "
        "Short-term variation is evaluated using robust "
        "median and MAD-based control limits."
    )


    control_col1, control_col2 = (
        st.columns(
            2
        )
    )


    with control_col1:

        frequency_cutoff = st.slider(
            "DCT frequency cutoff",
            min_value=5,
            max_value=min(
                200,
                len(
                    hourly_avg
                )
            ),
            value=min(
                50,
                len(
                    hourly_avg
                )
            ),
            step=5
        )


    with control_col2:

        n_std = st.slider(
            "Robust standard deviations",
            min_value=1.0,
            max_value=5.0,
            value=3.0,
            step=0.5
        )


    values = (
        hourly_avg[
            analysis_column
        ]
        .to_numpy()
    )


    coefficients = dct(
        values,
        norm="ortho"
    )


    low_pass_coefficients = (
        np.zeros_like(
            coefficients
        )
    )


    cutoff = min(
        frequency_cutoff,
        len(
            coefficients
        )
    )


    low_pass_coefficients[
        :cutoff
    ] = coefficients[
        :cutoff
    ]


    seasonal_baseline = idct(
        low_pass_coefficients,
        norm="ortho"
    )


    high_pass_coefficients = (
        coefficients.copy()
    )


    high_pass_coefficients[
        :cutoff
    ] = 0


    satv = idct(
        high_pass_coefficients,
        norm="ortho"
    )


    centre = np.median(
        satv
    )


    mad = np.median(
        np.abs(
            satv
            - centre
        )
    )


    robust_std = (
        1.4826
        * mad
    )


    lower_limit = (
        centre
        - n_std
        * robust_std
    )


    upper_limit = (
        centre
        + n_std
        * robust_std
    )


    lower_boundary = (
        seasonal_baseline
        + lower_limit
    )


    upper_boundary = (
        seasonal_baseline
        + upper_limit
    )


    outlier_mask = (
        (satv < lower_limit)
        |
        (satv > upper_limit)
    )


    outliers = (
        hourly_avg.loc[
            outlier_mask
        ]
        .copy()
    )


    fig = go.Figure()


    fig.add_trace(
        go.Scatter(
            x=hourly_avg[
                "time"
            ],
            y=hourly_avg[
                analysis_column
            ],
            mode="lines",
            name=weather_property,
            line=dict(
                color=series_color,
                width=2.5
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Value: %{y:.2f}"
                "<extra></extra>"
            )
        )
    )


    fig.add_trace(
        go.Scatter(
            x=hourly_avg[
                "time"
            ],
            y=upper_boundary,
            mode="lines",
            name="Upper SPC boundary",
            line=dict(
                color=UPPER_BOUNDARY_COLOR,
                dash="dash",
                width=1.8
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Upper boundary: %{y:.2f}"
                "<extra></extra>"
            )
        )
    )


    fig.add_trace(
        go.Scatter(
            x=hourly_avg[
                "time"
            ],
            y=lower_boundary,
            mode="lines",
            name="Lower SPC boundary",
            line=dict(
                color=LOWER_BOUNDARY_COLOR,
                dash="dash",
                width=1.8
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Lower boundary: %{y:.2f}"
                "<extra></extra>"
            )
        )
    )


    fig.add_trace(
        go.Scatter(
            x=outliers[
                "time"
            ],
            y=outliers[
                analysis_column
            ],
            mode="markers",
            name="Flagged observations",
            marker=dict(
                color=ANOMALY_COLOR,
                size=9
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Flagged value: %{y:.2f}"
                "<extra></extra>"
            )
        )
    )


    fig.update_layout(
        title=(
            f"{weather_property} with Robust SPC "
            f"· {region_identifier}"
        ),
        xaxis_title=None,
        yaxis_title=y_label,
        hovermode="x unified",
        height=560,
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font=dict(
            color=TEXT_COLOR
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


    fig.update_xaxes(
        showgrid=False,
        zeroline=False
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


    metric_col1, metric_col2, metric_col3 = (
        st.columns(
            3
        )
    )


    metric_col1.metric(
        "Flagged observations",
        int(
            outlier_mask.sum()
        )
    )


    metric_col2.metric(
        "Flagged percentage",
        f"{outlier_mask.mean() * 100:.2f}%"
    )


    metric_col3.metric(
        "Robust scale",
        f"{robust_std:.3f}"
    )


    if not outliers.empty:

        with st.expander(
            "Show flagged observations"
        ):

            flagged_table = (
                outliers[
                    [
                        "time",
                        analysis_column
                    ]
                ]
                .copy()
            )


            flagged_table[
                "SATV"
            ] = (
                satv[
                    outlier_mask
                ]
            )


            flagged_table = (
                flagged_table
                .rename(
                    columns={
                        analysis_column:
                            weather_property
                    }
                )
            )


            st.dataframe(
                flagged_table,
                use_container_width=True
            )


# LOF

with lof_tab:

    st.subheader(
        f"{weather_property} · Local Outlier Factor"
    )


    st.caption(
        "LOF identifies unusual observations using both "
        "the weather value and its hour-to-hour change."
    )


    control_col1, control_col2 = (
        st.columns(
            2
        )
    )


    with control_col1:

        contamination = st.slider(
            "Expected anomaly proportion",
            min_value=0.001,
            max_value=0.05,
            value=0.01,
            step=0.001
        )


    with control_col2:

        max_neighbors = max(
            2,
            min(
                50,
                len(
                    hourly_avg
                ) - 1
            )
        )


        default_neighbors = min(
            20,
            max_neighbors
        )


        n_neighbors = st.slider(
            "Number of neighbours",
            min_value=2,
            max_value=max_neighbors,
            value=default_neighbors,
            step=1
        )


    lof_df = (
        hourly_avg.copy()
    )


    lof_df[
        "change"
    ] = (
        lof_df[
            analysis_column
        ]
        .diff()
    )


    lof_df = (
        lof_df
        .dropna()
        .reset_index(
            drop=True
        )
    )


    lof_features = (
        lof_df[
            [
                analysis_column,
                "change"
            ]
        ]
        .to_numpy()
    )


    scaler = StandardScaler()


    scaled_features = (
        scaler.fit_transform(
            lof_features
        )
    )


    lof = LocalOutlierFactor(
        n_neighbors=n_neighbors,
        contamination=contamination
    )


    labels = lof.fit_predict(
        scaled_features
    )


    lof_df[
        "lof_score"
    ] = (
        -lof.negative_outlier_factor_
    )


    lof_df[
        "is_anomaly"
    ] = (
        labels == -1
    )


    anomalies = (
        lof_df[
            lof_df[
                "is_anomaly"
            ]
        ]
        .copy()
    )


    fig = go.Figure()


    fig.add_trace(
        go.Scatter(
            x=lof_df[
                "time"
            ],
            y=lof_df[
                analysis_column
            ],
            mode="lines",
            name=weather_property,
            line=dict(
                color=series_color,
                width=2.5
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Value: %{y:.2f}"
                "<extra></extra>"
            )
        )
    )


    fig.add_trace(
        go.Scatter(
            x=anomalies[
                "time"
            ],
            y=anomalies[
                analysis_column
            ],
            mode="markers",
            name="LOF anomalies",
            marker=dict(
                color=ANOMALY_COLOR,
                size=10
            ),
            customdata=anomalies[
                [
                    "change",
                    "lof_score"
                ]
            ],
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b>"
                "<br>Value: %{y:.2f}"
                "<br>Change: %{customdata[0]:.2f}"
                "<br>LOF score: %{customdata[1]:.2f}"
                "<extra></extra>"
            )
        )
    )


    fig.update_layout(
        title=(
            f"{weather_property} with LOF Anomalies "
            f"· {region_identifier}"
        ),
        xaxis_title=None,
        yaxis_title=y_label,
        hovermode="x unified",
        height=560,
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font=dict(
            color=TEXT_COLOR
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


    fig.update_xaxes(
        showgrid=False,
        zeroline=False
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


    metric_col1, metric_col2, metric_col3 = (
        st.columns(
            3
        )
    )


    metric_col1.metric(
        "Detected anomalies",
        int(
            lof_df[
                "is_anomaly"
            ]
            .sum()
        )
    )


    metric_col2.metric(
        "Anomaly percentage",
        (
            f"{lof_df['is_anomaly'].mean() * 100:.2f}%"
        )
    )


    metric_col3.metric(
        "Maximum LOF score",
        f"{lof_df['lof_score'].max():.2f}"
    )


    if not anomalies.empty:

        with st.expander(
            "Show detected anomalies"
        ):

            anomaly_table = (
                anomalies[
                    [
                        "time",
                        analysis_column,
                        "change",
                        "lof_score"
                    ]
                ]
                .copy()
                .rename(
                    columns={
                        analysis_column:
                            weather_property,

                        "change":
                            "Hourly change",

                        "lof_score":
                            "LOF score"
                    }
                )
            )


            st.dataframe(
                anomaly_table,
                use_container_width=True
            )