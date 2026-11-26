import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from nve_api import load_nve_data


TEMPERATURE_COLOR = "#C96B7C"
PRECIPITATION_COLOR = "#6F9FA3"
ZERO_LINE_COLOR = "#8D6758"

GRID_COLOR = "#E2D5CD"
TEXT_COLOR = "#5C4638"
BACKGROUND_COLOR = "#FFF7F2"


st.title("Weather & Reservoir Correlation")

st.caption(
    "Explore how weekly weather variables relate to reservoir filling "
    "using selectable lag and rolling-window settings."
)


# Shared map selection

selected_area_type = st.session_state.get(
    "selected_area_type",
    "EL"
)

selected_area = st.session_state.get(
    "selected_area",
    "NO3"
)


st.info(
    f"Shared map selection: "
    f"{selected_area_type} {selected_area}"
)


# Load weather data

@st.cache_data
def load_weather_summary():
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
                "temperature_2m":
                    "mean",

                "precipitation":
                    "sum"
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


reservoir_df = load_nve_data()

weekly_weather = (
    load_weather_summary()
)


# Correlation settings

st.subheader(
    "Correlation settings"
)


area_type_options = [
    "EL",
    "NO",
    "VASS"
]


default_area_type = (
    selected_area_type
    if selected_area_type
    in area_type_options
    else "EL"
)


settings_col1, settings_col2, settings_col3 = (
    st.columns(
        3
    )
)


with settings_col1:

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
    area_type
    == selected_area_type
    and selected_area
    in area_options
):

    default_index = (
        area_options.index(
            selected_area
        )
    )

else:

    default_index = 0


with settings_col2:

    area_number = st.selectbox(
        "Area",
        area_options,
        index=default_index
    )


with settings_col3:

    weather_property = st.selectbox(
        "Weather property",
        [
            "Temperature",
            "Precipitation"
        ]
    )


if (
    area_type != "EL"
    or area_number != "NO3"
):

    st.caption(
        "Saved historical weather observations are "
        "from the NO3 weather dataset. Correlation results "
        "for another reservoir region should therefore be "
        "interpreted as exploratory scenario analysis."
    )


# Convert selected area to NVE number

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


# Reservoir series

reservoir_series = (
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


if reservoir_series.empty:

    st.error(
        "No reservoir data is available "
        "for the selected area."
    )

    st.stop()


# Combine reservoir and weather data

correlation_data = (
    reservoir_series
    .rename(
        "fill_level"
    )
    .to_frame()
    .join(
        weekly_weather,
        how="inner"
    )
)


if correlation_data.empty:

    st.error(
        "No overlapping reservoir and weather "
        "observations were found."
    )

    st.stop()


# Weather settings

if weather_property == "Temperature":

    weather_column = (
        "temperature_mean"
    )

    default_lag = 4

    line_color = (
        TEMPERATURE_COLOR
    )

else:

    weather_column = (
        "precipitation_sum"
    )

    default_lag = 0

    line_color = (
        PRECIPITATION_COLOR
    )


control_col1, control_col2 = (
    st.columns(
        2
    )
)


with control_col1:

    lag = st.slider(
        "Lag (weeks)",
        min_value=0,
        max_value=12,
        value=default_lag,
        step=1,
        help=(
            "Positive lag means the weather variable "
            "is shifted earlier relative to reservoir filling."
        )
    )


with control_col2:

    window = st.slider(
        "Rolling window (weeks)",
        min_value=4,
        max_value=52,
        value=24,
        step=4
    )


# Sliding window correlation

def sliding_window_correlation(
    data,
    weather_column,
    reservoir_column="fill_level",
    lag=0,
    window=24
):
    """
    Calculate rolling correlation between reservoir filling
    and a selected weather variable.
    """

    df = data[
        [
            reservoir_column,
            weather_column
        ]
    ].dropna().copy()


    df[
        "weather_lagged"
    ] = (
        df[
            weather_column
        ]
        .shift(
            lag
        )
    )


    df[
        "correlation"
    ] = (
        df[
            reservoir_column
        ]
        .rolling(
            window=window
        )
        .corr(
            df[
                "weather_lagged"
            ]
        )
    )


    return df


correlation_result = (
    sliding_window_correlation(
        data=correlation_data,
        weather_column=weather_column,
        lag=lag,
        window=window
    )
)


plot_data = (
    correlation_result
    .dropna(
        subset=[
            "correlation"
        ]
    )
)


if plot_data.empty:

    st.warning(
        "There are not enough observations for "
        "the selected lag and window settings."
    )

    st.stop()


# Summary metrics

metric_col1, metric_col2, metric_col3 = (
    st.columns(
        3
    )
)


metric_col1.metric(
    "Mean correlation",
    f"{plot_data['correlation'].mean():.2f}"
)


metric_col2.metric(
    "Minimum correlation",
    f"{plot_data['correlation'].min():.2f}"
)


metric_col3.metric(
    "Maximum correlation",
    f"{plot_data['correlation'].max():.2f}"
)


# Correlation chart

fig = go.Figure()


fig.add_trace(
    go.Scatter(
        x=plot_data.index,
        y=plot_data[
            "correlation"
        ],
        mode="lines",
        name="Rolling correlation",
        line=dict(
            color=line_color,
            width=3
        ),
        hovertemplate=(
            "<b>%{x|%d %b %Y}</b>"
            "<br>Correlation: %{y:.3f}"
            "<extra></extra>"
        )
    )
)


fig.add_hline(
    y=0,
    line_dash="dash",
    line_color=ZERO_LINE_COLOR,
    opacity=0.7
)


fig.update_layout(
    title=(
        f"{weather_property} vs Reservoir Filling "
        f"· {area_type} {area_number}"
    ),
    xaxis_title=None,
    yaxis_title="Correlation",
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
        -1,
        1
    ],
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


# Interpretation

mean_corr = (
    plot_data[
        "correlation"
    ]
    .mean()
)


mean_abs_corr = (
    plot_data[
        "correlation"
    ]
    .abs()
    .mean()
)


st.caption(
    f"Mean correlation: {mean_corr:.3f} "
    f"• Mean absolute correlation: "
    f"{mean_abs_corr:.3f} "
    f"• Lag: {lag} weeks "
    f"• Window: {window} weeks"
)