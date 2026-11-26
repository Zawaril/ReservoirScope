import streamlit as st
import plotly.graph_objects as go

import pandas as pd
import requests
from io import StringIO

from nve_api import load_nve_data
from forecasting import (
    train_forecast_model,
    forecast_future
)


HISTORICAL_COLOR = "#7FA7C4"
FORECAST_COLOR = "#C96B7C"

GRID_COLOR = "#E2D5CD"
TEXT_COLOR = "#5C4638"
BACKGROUND_COLOR = "#FFF7F2"


st.title("Reservoir Forecasting")

st.caption(
    "Forecast future reservoir filling using historical "
    "reservoir levels, seasonality, and optional external inputs."
)


# Read shared map settings

selected_area_type = st.session_state.get(
    "selected_area_type",
    "EL"
)

selected_area = st.session_state.get(
    "selected_area",
    "NO3"
)

map_start_date = st.session_state.get(
    "map_start_date"
)

map_end_date = st.session_state.get(
    "map_end_date"
)


# Norges Bank currency data

@st.cache_data(show_spinner=False)
def load_currency_data(
    start_date,
    end_date
):
    """
    Download EUR/NOK and USD/NOK exchange rates
    from Norges Bank and aggregate to weekly values.
    """

    currencies = [
        "EUR",
        "USD"
    ]

    all_rates = []

    for currency in currencies:

        url = (
            "https://data.norges-bank.no/api/data/"
            f"EXR/B.{currency}.NOK.SP"
        )

        params = {
            "format": "csv",
            "startPeriod": start_date,
            "endPeriod": end_date,
            "locale": "en"
        }

        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        currency_df = pd.read_csv(
            StringIO(
                response.text
            ),
            sep=";"
        )

        currency_df[
            "currency"
        ] = currency

        all_rates.append(
            currency_df
        )

    currency_df = pd.concat(
        all_rates,
        ignore_index=True
    )

    currency_df[
        "TIME_PERIOD"
    ] = pd.to_datetime(
        currency_df[
            "TIME_PERIOD"
        ]
    )

    currency_df[
        "OBS_VALUE"
    ] = pd.to_numeric(
        currency_df[
            "OBS_VALUE"
        ],
        errors="coerce"
    )

    daily_currency = (
        currency_df[
            [
                "TIME_PERIOD",
                "currency",
                "OBS_VALUE"
            ]
        ]
        .pivot(
            index="TIME_PERIOD",
            columns="currency",
            values="OBS_VALUE"
        )
        .sort_index()
    )

    weekly_currency = (
        daily_currency
        .resample(
            "W-SUN"
        )
        .mean()
        .rename(
            columns={
                "EUR": "eur_nok",
                "USD": "usd_nok"
            }
        )
    )

    return weekly_currency


# Historical weather

@st.cache_data
def load_weather_data():
    """
    Load saved NO3 weather observations and
    aggregate them to weekly resolution.
    """

    weather_df = pd.read_parquet(
        "data/no3_hourly_summary.parquet"
    )

    weather_df[
        "time"
    ] = pd.to_datetime(
        weather_df[
            "time"
        ]
    )

    weekly_weather = (
        weather_df
        .set_index(
            "time"
        )
        .resample(
            "W-SUN"
        )
        .agg(
            {
                "temperature_2m": "mean",
                "precipitation": "sum"
            }
        )
        .rename(
            columns={
                "temperature_2m":
                    "temperature_mean",

                "precipitation":
                    "precipitation_sum"
            }
        )
    )

    return weekly_weather


# Forecast settings

st.subheader(
    "Forecast settings"
)


area_type_options = [
    "EL",
    "NO",
    "VASS"
]

default_area_type = (
    selected_area_type
    if selected_area_type in area_type_options
    else "EL"
)


control_col1, control_col2, control_col3, control_col4 = (
    st.columns(
        [1.1, 1.1, 1.1, 1.1]
    )
)


with control_col1:

    area_type = st.selectbox(
        "Area type",
        area_type_options,
        index=area_type_options.index(
            default_area_type
        )
    )


if area_type == "EL":

    area_options = [
        "NO1",
        "NO2",
        "NO3",
        "NO4",
        "NO5"
    ]

elif area_type == "NO":

    area_options = [
        "1"
    ]

else:

    area_options = [
        "1",
        "2",
        "3"
    ]


if (
    area_type == selected_area_type
    and selected_area in area_options
):

    default_index = area_options.index(
        selected_area
    )

else:

    default_index = 0


with control_col2:

    area_number = st.selectbox(
        "Area",
        area_options,
        index=default_index
    )


with control_col3:

    history_weeks = st.selectbox(
        "Training history",
        [
            104,
            156,
            260,
            520
        ],
        index=2,
        format_func=lambda value:
            f"{value} weeks"
    )


with control_col4:

    horizon = st.selectbox(
        "Forecast horizon",
        [
            4,
            8,
            12,
            16,
            20,
            26
        ],
        index=2,
        format_func=lambda value:
            f"{value} weeks"
    )


lag_col, season_col = st.columns(
    [1, 3]
)


with lag_col:

    lags = st.slider(
        "Lag features",
        min_value=1,
        max_value=20,
        value=8
    )


with season_col:

    st.caption(
        "Annual week-of-year seasonality is automatically "
        "included using sine and cosine features."
    )


# External inputs

st.subheader(
    "External inputs"
)


exchange_rates = st.multiselect(
    "Exchange rates to include",
    [
        "EUR/NOK",
        "USD/NOK"
    ],
    default=[]
)


weather_inputs = st.multiselect(
    "Weather inputs",
    [
        "Temperature",
        "Precipitation"
    ],
    default=[]
)


use_temperature = (
    "Temperature"
    in weather_inputs
)

use_precipitation = (
    "Precipitation"
    in weather_inputs
)

use_eur = (
    "EUR/NOK"
    in exchange_rates
)

use_usd = (
    "USD/NOK"
    in exchange_rates
)


future_temperature = None
future_precipitation = None
future_eur = None
future_usd = None


if (
    use_temperature
    or use_precipitation
):

    if not (
        area_type == "EL"
        and area_number == "NO3"
    ):

        st.warning(
            "Historical weather observations currently available "
            "for forecasting are from NO3. Weather-based forecasts "
            "for another region should therefore be interpreted "
            "as scenario analysis."
        )


scenario_inputs = []

if use_temperature:

    scenario_inputs.append(
        "temperature"
    )

if use_precipitation:

    scenario_inputs.append(
        "precipitation"
    )

if use_eur:

    scenario_inputs.append(
        "eur"
    )

if use_usd:

    scenario_inputs.append(
        "usd"
    )


if scenario_inputs:

    st.caption(
        "Future external inputs are held constant "
        "throughout the forecast horizon."
    )


scenario_columns = st.columns(
    max(
        1,
        len(
            scenario_inputs
        )
    )
)


scenario_index = 0


if use_temperature:

    with scenario_columns[
        scenario_index
    ]:

        future_temperature = st.number_input(
            "Future temperature (°C)",
            value=5.0,
            step=0.5
        )

    scenario_index += 1


if use_precipitation:

    with scenario_columns[
        scenario_index
    ]:

        future_precipitation = st.number_input(
            "Future precipitation (mm/week)",
            value=20.0,
            step=1.0,
            min_value=0.0
        )

    scenario_index += 1


if use_eur:

    with scenario_columns[
        scenario_index
    ]:

        future_eur = st.number_input(
            "Future EUR/NOK",
            value=11.50,
            step=0.10
        )

    scenario_index += 1


if use_usd:

    with scenario_columns[
        scenario_index
    ]:

        future_usd = st.number_input(
            "Future USD/NOK",
            value=10.50,
            step=0.10
        )


# Load reservoir data

try:

    reservoir_df = load_nve_data()

except Exception as error:

    st.error(
        "Reservoir data could not be loaded from the NVE API: "
        f"{error}"
    )

    st.stop()


if area_type == "EL":

    selected_number = int(
        area_number.replace(
            "NO",
            ""
        )
    )

else:

    selected_number = int(
        area_number
    )


series = (
    reservoir_df[
        (
            reservoir_df[
                "area_type"
            ]
            == area_type
        )
        & (
            reservoir_df[
                "area_number"
            ]
            == selected_number
        )
    ]
    .sort_values(
        "date"
    )
    .set_index(
        "date"
    )[
        "fill_level"
    ]
    .dropna()
)


if series.empty:

    st.error(
        "No reservoir data is available "
        "for the selected area."
    )

    st.stop()


st.caption(
    f"Available observations: {len(series)} "
    f"• {series.index.min().date()} to "
    f"{series.index.max().date()}"
)


# Build historical external inputs

exogenous_data = None


if (
    use_temperature
    or use_precipitation
    or use_eur
    or use_usd
):

    exogenous_data = pd.DataFrame(
        index=series.index
    )


    if (
        use_temperature
        or use_precipitation
    ):

        try:

            weather_data = (
                load_weather_data()
            )

        except Exception as error:

            st.error(
                "Historical weather data could not be loaded: "
                f"{error}"
            )

            st.stop()


        if use_temperature:

            exogenous_data[
                "temperature_mean"
            ] = weather_data[
                "temperature_mean"
            ]


        if use_precipitation:

            exogenous_data[
                "precipitation_sum"
            ] = weather_data[
                "precipitation_sum"
            ]


    if (
        use_eur
        or use_usd
    ):

        currency_start = (
            series.index.min()
            .strftime(
                "%Y-%m-%d"
            )
        )

        currency_end = (
            series.index.max()
            .strftime(
                "%Y-%m-%d"
            )
        )

        try:

            currency_data = (
                load_currency_data(
                    currency_start,
                    currency_end
                )
            )


            if use_eur:

                exogenous_data[
                    "eur_nok"
                ] = currency_data[
                    "eur_nok"
                ]


            if use_usd:

                exogenous_data[
                    "usd_nok"
                ] = currency_data[
                    "usd_nok"
                ]


        except Exception as error:

            st.error(
                "Norges Bank exchange-rate data "
                f"could not be loaded: {error}"
            )

            st.stop()


# Configuration

with st.expander(
    "Current forecast configuration"
):

    st.write(
        {
            "Area type":
                area_type,

            "Area":
                area_number,

            "Training history":
                history_weeks,

            "Lag features":
                lags,

            "Forecast horizon":
                horizon,

            "Annual seasonality":
                True,

            "Temperature":
                use_temperature,

            "Precipitation":
                use_precipitation,

            "EUR/NOK":
                use_eur,

            "USD/NOK":
                use_usd,

            "Future temperature":
                future_temperature,

            "Future precipitation":
                future_precipitation,

            "Future EUR/NOK":
                future_eur,

            "Future USD/NOK":
                future_usd,

            "Map start date":
                map_start_date,

            "Map end date":
                map_end_date
        }
    )


# Generate forecast

generate_forecast = st.button(
    "Generate forecast",
    type="primary"
)


if generate_forecast:

    if history_weeks <= lags:

        st.error(
            "Training history must be longer "
            "than the number of lag features."
        )

        st.stop()


    with st.spinner(
        "Training River model and generating forecast..."
    ):

        try:

            model, history = (
                train_forecast_model(
                    series=series,
                    history_weeks=history_weeks,
                    lags=lags,
                    exogenous_data=exogenous_data,
                    use_temperature=use_temperature,
                    use_precipitation=use_precipitation,
                    use_eur=use_eur,
                    use_usd=use_usd
                )
            )


            forecast = forecast_future(
                model=model,
                history=history,
                lags=lags,
                horizon=horizon,
                future_temperature=(
                    future_temperature
                    if use_temperature
                    else None
                ),
                future_precipitation=(
                    future_precipitation
                    if use_precipitation
                    else None
                ),
                future_eur=(
                    future_eur
                    if use_eur
                    else None
                ),
                future_usd=(
                    future_usd
                    if use_usd
                    else None
                )
            )

        except Exception as error:

            st.error(
                "The forecast could not be generated with the "
                f"selected settings: {error}"
            )

            st.stop()


    st.divider()


    # Forecast summary

    metric_col1, metric_col2, metric_col3 = (
        st.columns(
            3
        )
    )


    metric_col1.metric(
        "Latest filling",
        f"{history.iloc[-1]:.1%}"
    )


    metric_col2.metric(
        "Forecast ending",
        f"{forecast.iloc[-1]:.1%}"
    )


    forecast_change = (
        forecast.iloc[-1]
        - history.iloc[-1]
    )


    metric_col3.metric(
        "Forecast change",
        f"{forecast_change:+.1%}"
    )


    # Main forecast chart

    history_plot = history.tail(
        104
    )


    fig = go.Figure()


    fig.add_trace(
        go.Scatter(
            x=history_plot.index,
            y=history_plot.values,
            mode="lines",
            name="Observed",
            line=dict(
                color=HISTORICAL_COLOR,
                width=3
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y}</b>"
                "<br>Observed: %{y:.1%}"
                "<extra></extra>"
            )
        )
    )


    forecast_x = (
        [
            history_plot.index[-1]
        ]
        + list(
            forecast.index
        )
    )


    forecast_y = (
        [
            history_plot.iloc[-1]
        ]
        + list(
            forecast.values
        )
    )


    fig.add_trace(
        go.Scatter(
            x=forecast_x,
            y=forecast_y,
            mode="lines+markers",
            name="Forecast",
            line=dict(
                color=FORECAST_COLOR,
                width=3
            ),
            marker=dict(
                color=FORECAST_COLOR,
                size=7
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y}</b>"
                "<br>Forecast: %{y:.1%}"
                "<extra></extra>"
            )
        )
    )


    fig.add_vline(
        x=history.index.max(),
        line_dash="dash",
        line_color=TEXT_COLOR,
        opacity=0.5
    )


    fig.update_layout(
        title=(
            f"Reservoir filling · "
            f"{area_type}, {area_number}"
        ),
        xaxis_title=None,
        yaxis_title="Reservoir filling",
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
        range=[
            0,
            1
        ],
        tickformat=".0%",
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


    st.caption(
        "Each future week is predicted recursively using "
        "the preceding observed or predicted reservoir values."
    )


    # Animated forecast

    with st.expander(
        "Play forecast animation",
        expanded=False
    ):

        animation_dates = list(
            forecast.index
        )

        animation_values = list(
            forecast.values
        )


        animated_fig = go.Figure()


        animated_fig.add_trace(
            go.Scatter(
                x=history_plot.index,
                y=history_plot.values,
                mode="lines",
                name="Observed",
                line=dict(
                    color=HISTORICAL_COLOR,
                    width=3
                ),
                hovertemplate=(
                    "<b>%{x|%d %b %Y}</b>"
                    "<br>Observed: %{y:.1%}"
                    "<extra></extra>"
                )
            )
        )


        animated_fig.add_trace(
            go.Scatter(
                x=[
                    history_plot.index[-1]
                ],
                y=[
                    history_plot.iloc[-1]
                ],
                mode="lines+markers",
                name="Forecast",
                line=dict(
                    color=FORECAST_COLOR,
                    width=3
                ),
                marker=dict(
                    color=FORECAST_COLOR,
                    size=7
                ),
                hovertemplate=(
                    "<b>%{x|%d %b %Y}</b>"
                    "<br>Forecast: %{y:.1%}"
                    "<extra></extra>"
                )
            )
        )


        frames = []


        for i in range(
            len(
                animation_dates
            )
        ):

            frame_x = (
                [
                    history_plot.index[-1]
                ]
                + animation_dates[
                    :i + 1
                ]
            )

            frame_y = (
                [
                    history_plot.iloc[-1]
                ]
                + animation_values[
                    :i + 1
                ]
            )


            frames.append(
                go.Frame(
                    data=[
                        go.Scatter(
                            x=history_plot.index,
                            y=history_plot.values,
                            mode="lines",
                            line=dict(
                                color=HISTORICAL_COLOR,
                                width=3
                            )
                        ),

                        go.Scatter(
                            x=frame_x,
                            y=frame_y,
                            mode="lines+markers",
                            line=dict(
                                color=FORECAST_COLOR,
                                width=3
                            ),
                            marker=dict(
                                color=FORECAST_COLOR,
                                size=7
                            )
                        )
                    ],
                    name=str(
                        i
                    )
                )
            )


        animated_fig.frames = (
            frames
        )


        slider_steps = []


        for i, forecast_date in enumerate(
            animation_dates
        ):

            slider_steps.append(
                {
                    "label":
                        forecast_date.strftime(
                            "%d %b"
                        ),

                    "method":
                        "animate",

                    "args": [
                        [
                            str(
                                i
                            )
                        ],
                        {
                            "mode":
                                "immediate",

                            "frame": {
                                "duration":
                                    300,

                                "redraw":
                                    True
                            },

                            "transition": {
                                "duration":
                                    100
                            }
                        }
                    ]
                }
            )


        animated_fig.update_layout(
            title=(
                f"Reservoir filling · "
                f"{area_type}, {area_number}"
            ),

            xaxis_title=None,

            yaxis_title=
                "Reservoir filling",

            height=
                560,

            hovermode=
                "x unified",

            paper_bgcolor=
                BACKGROUND_COLOR,

            plot_bgcolor=
                BACKGROUND_COLOR,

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
                b=40
            ),

            updatemenus=[
                {
                    "type":
                        "buttons",

                    "direction":
                        "left",

                    "showactive":
                        False,

                    "x":
                        0,

                    "y":
                        1.12,

                    "buttons": [
                        {
                            "label":
                                "▶ Play",

                            "method":
                                "animate",

                            "args": [
                                None,
                                {
                                    "frame": {
                                        "duration":
                                            500,

                                        "redraw":
                                            True
                                    },

                                    "transition": {
                                        "duration":
                                            100
                                    },

                                    "fromcurrent":
                                        True,

                                    "mode":
                                        "immediate"
                                }
                            ]
                        },

                        {
                            "label":
                                "⏸ Pause",

                            "method":
                                "animate",

                            "args": [
                                [
                                    None
                                ],
                                {
                                    "frame": {
                                        "duration":
                                            0,

                                        "redraw":
                                            False
                                    },

                                    "transition": {
                                        "duration":
                                            0
                                    },

                                    "mode":
                                        "immediate"
                                }
                            ]
                        }
                    ]
                }
            ],

            sliders=[
                {
                    "active":
                        0,

                    "currentvalue": {
                        "prefix":
                            "Forecast week: "
                    },

                    "pad": {
                        "t":
                            40
                    },

                    "steps":
                        slider_steps
                }
            ]
        )


        animated_fig.add_vline(
            x=history.index.max(),
            line_dash="dash",
            line_color=TEXT_COLOR,
            opacity=0.5
        )


        animated_fig.update_xaxes(
            showgrid=False,
            zeroline=False
        )


        animated_fig.update_yaxes(
            range=[
                0,
                1
            ],
            tickformat=".0%",
            gridcolor=GRID_COLOR,
            zeroline=False
        )


        st.plotly_chart(
            animated_fig,
            use_container_width=True,
            config={
                "displaylogo":
                    False
            }
        )


    # Forecast table

    with st.expander(
        "Forecast values",
        expanded=False
    ):

        forecast_table = (
            forecast
            .rename(
                "Forecast filling level"
            )
            .to_frame()
        )


        forecast_table[
            "Forecast filling (%)"
        ] = (
            forecast_table[
                "Forecast filling level"
            ]
            * 100
        ).round(
            2
        )


        st.dataframe(
            forecast_table[
                [
                    "Forecast filling (%)"
                ]
            ],
            use_container_width=True
        )


    selected_features = [
        "reservoir lags",
        "annual seasonality"
    ]


    if use_temperature:

        selected_features.append(
            "temperature"
        )


    if use_precipitation:

        selected_features.append(
            "precipitation"
        )


    if use_eur:

        selected_features.append(
            "EUR/NOK"
        )


    if use_usd:

        selected_features.append(
            "USD/NOK"
        )


    st.caption(
        "Model inputs: "
        + ", ".join(
            selected_features
        )
        + "."
    )