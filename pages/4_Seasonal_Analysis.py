import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import numpy as np
import pandas as pd

from scipy.signal import spectrogram
from statsmodels.tsa.seasonal import STL

from nve_api import load_nve_data


OBSERVED_COLOR = "#C7D9E8"
TREND_COLOR = "#DCC8E3"
SEASONAL_COLOR = "#F3C7A6"
RESIDUAL_COLOR = "#E7A6B2"

GRID_COLOR = "#EADFD8"
TEXT_COLOR = "#5C4638"
BACKGROUND_COLOR = "#FFF7F2"


st.title("Seasonal and Frequency Analysis")

st.caption(
    "Explore seasonal patterns and frequency behaviour in "
    "Norwegian reservoir filling levels."
)


# Load reservoir data

reservoir_df = load_nve_data()


# Analysis settings

st.subheader(
    "Analysis settings"
)

area_col1, area_col2 = st.columns(
    2
)


with area_col1:

    area_type = st.selectbox(
        "Area type",
        [
            "EL",
            "NO",
            "VASS"
        ]
    )


area_df = (
    reservoir_df[
        reservoir_df[
            "area_type"
        ]
        == area_type
    ]
    .copy()
)


area_numbers = sorted(
    area_df[
        "area_number"
    ]
    .dropna()
    .unique()
)


with area_col2:

    area_number = st.selectbox(
        "Area",
        area_numbers
    )


selected_df = (
    area_df[
        area_df[
            "area_number"
        ]
        == area_number
    ][
        [
            "date",
            "fill_level"
        ]
    ]
    .dropna()
    .sort_values(
        "date"
    )
)


st.caption(
    f"Selected area: {area_type} {area_number} "
    f"• {len(selected_df)} observations"
)


# Analysis tabs

stl_tab, spectrogram_tab = st.tabs(
    [
        "STL Decomposition",
        "Spectrogram"
    ]
)


# STL decomposition

with stl_tab:

    st.subheader(
        "STL Decomposition"
    )

    st.caption(
        "Separate reservoir filling into observed, trend, "
        "seasonal, and residual components. "
        "A 52-week period approximates one calendar year."
    )


    control_col1, control_col2 = st.columns(
        2
    )


    with control_col1:

        seasonal = st.slider(
            "Seasonal smoother",
            min_value=7,
            max_value=51,
            value=13,
            step=2
        )


    with control_col2:

        trend = st.slider(
            "Trend smoother (weeks)",
            min_value=53,
            max_value=157,
            value=81,
            step=2
        )


    robust = st.checkbox(
        "Use robust fitting",
        value=True
    )


    st.caption(
        "Smaller smoother values allow faster changes, while "
        "larger values produce smoother components."
    )


    series = (
        selected_df
        .set_index(
            "date"
        )[
            "fill_level"
        ]
        .sort_index()
    )


    try:

        if len(series) < 104:

            raise ValueError(
                "At least 104 weekly observations are required "
                "for the STL decomposition."
            )


        stl = STL(
            series,
            period=52,
            seasonal=seasonal,
            trend=trend,
            robust=robust
        )


        result = stl.fit()


        decomposition_df = pd.DataFrame(
            {
                "Observed":
                    series,

                "Trend":
                    result.trend,

                "Seasonal":
                    result.seasonal,

                "Residual":
                    result.resid
            }
        )


        stl_fig = make_subplots(
            rows=4,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.04,
            subplot_titles=[
                "Observed",
                "Trend",
                "Seasonal",
                "Residual"
            ]
        )


        components = [
            "Observed",
            "Trend",
            "Seasonal",
            "Residual"
        ]


        component_colors = {
            "Observed":
                OBSERVED_COLOR,

            "Trend":
                TREND_COLOR,

            "Seasonal":
                SEASONAL_COLOR,

            "Residual":
                RESIDUAL_COLOR
        }


        for row_number, component in enumerate(
            components,
            start=1
        ):

            stl_fig.add_trace(
                go.Scatter(
                    x=decomposition_df.index,
                    y=decomposition_df[
                        component
                    ],
                    mode="lines",
                    name=component,
                    showlegend=False,
                    line=dict(
                        color=component_colors[
                            component
                        ],
                        width=2.5
                    ),
                    hovertemplate=(
                        "<b>%{x|%d %b %Y}</b>"
                        f"<br>{component}: "
                        "%{y:.3f}"
                        "<extra></extra>"
                    )
                ),
                row=row_number,
                col=1
            )


            stl_fig.update_yaxes(
                title_text=component,
                row=row_number,
                col=1
            )


        stl_fig.update_xaxes(
            title_text="Observation date",
            row=4,
            col=1
        )


        stl_fig.update_layout(
            title=(
                "Reservoir Filling · STL Decomposition "
                f"· {area_type} {area_number}"
            ),
            height=850,
            hovermode="x unified",
            paper_bgcolor=BACKGROUND_COLOR,
            plot_bgcolor=BACKGROUND_COLOR,
            font=dict(
                color=TEXT_COLOR
            ),
            margin=dict(
                l=70,
                r=30,
                t=80,
                b=50
            )
        )


        stl_fig.update_xaxes(
            showgrid=False,
            zeroline=False
        )


        stl_fig.update_yaxes(
            gridcolor=GRID_COLOR,
            zeroline=False
        )


        st.plotly_chart(
            stl_fig,
            use_container_width=True,
            config={
                "displaylogo":
                    False
            }
        )


        reconstruction = (
            decomposition_df[
                "Trend"
            ]
            + decomposition_df[
                "Seasonal"
            ]
            + decomposition_df[
                "Residual"
            ]
        )


        max_reconstruction_error = (
            (
                decomposition_df[
                    "Observed"
                ]
                - reconstruction
            )
            .abs()
            .max()
        )


        metric_col1, metric_col2 = st.columns(
            2
        )


        metric_col1.metric(
            "Weekly observations",
            f"{len(series):,}"
        )


        metric_col2.metric(
            "Maximum reconstruction error",
            f"{max_reconstruction_error:.2e}"
        )


        st.caption(
            "Components use filling fractions, so 0.1 corresponds "
            "to ten percentage points."
        )


    except ValueError as error:

        st.warning(
            str(error)
        )


# Spectrogram

with spectrogram_tab:

    st.subheader(
        "Spectrogram"
    )


    st.caption(
        "Inspect how the strength of recurring reservoir variation "
        "changes over time. Longer windows improve frequency resolution "
        "but reduce time resolution."
    )


    max_window = min(
        208,
        len(
            selected_df
        )
    )


    if max_window < 52:

        st.warning(
            "Not enough observations are available "
            "for spectrogram analysis."
        )

        st.stop()


    control_col1, control_col2 = st.columns(
        2
    )


    with control_col1:

        window_length = st.slider(
            "Window length (weeks)",
            min_value=52,
            max_value=max_window,
            value=min(
                104,
                max_window
            ),
            step=13
        )


    with control_col2:

        window_overlap = st.slider(
            "Window overlap (weeks)",
            min_value=0,
            max_value=window_length - 1,
            value=min(
                78,
                window_length - 1
            ),
            step=1
        )


    st.caption(
        "A longer window improves frequency resolution, "
        "while greater overlap produces more closely spaced "
        "time windows."
    )


    spectrum_series = (
        selected_df
        .set_index(
            "date"
        )[
            "fill_level"
        ]
        .sort_index()
    )


    values = spectrum_series.to_numpy(
        dtype=float
    )


    samples_per_year = (
        365.25 / 7
    )


    frequencies, elapsed_years, power_density = (
        spectrogram(
            values,
            fs=samples_per_year,
            window="hann",
            nperseg=window_length,
            noverlap=window_overlap,
            detrend="linear",
            scaling="density",
            mode="psd"
        )
    )


    window_dates = (
        spectrum_series.index[
            0
        ]
        + pd.to_timedelta(
            elapsed_years * 365.25,
            unit="D"
        )
    )


    power_db = (
        10
        * np.log10(
            np.maximum(
                power_density,
                np.finfo(
                    float
                ).tiny
            )
        )
    )


    spectrogram_fig = go.Figure(
        data=go.Heatmap(
            x=window_dates,
            y=frequencies,
            z=power_db,
            colorscale="Viridis",
            colorbar=dict(
                title="Power density (dB)"
            ),
            hovertemplate=(
                "<b>%{x|%d %b %Y}</b>"
                "<br>Frequency: %{y:.2f} cycles/year"
                "<br>Power density: %{z:.2f} dB"
                "<extra></extra>"
            )
        )
    )


    spectrogram_fig.update_layout(
        title=(
            "Reservoir Filling Spectrogram "
            f"· {area_type} {area_number}"
        ),
        xaxis_title="Window centre date",
        yaxis_title="Frequency (cycles per year)",
        height=600,
        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=BACKGROUND_COLOR,
        font=dict(
            color=TEXT_COLOR
        ),
        margin=dict(
            l=60,
            r=40,
            t=70,
            b=45
        )
    )


    spectrogram_fig.update_xaxes(
        showgrid=False,
        zeroline=False
    )


    spectrogram_fig.update_yaxes(
        gridcolor=GRID_COLOR,
        zeroline=False
    )


    st.plotly_chart(
        spectrogram_fig,
        use_container_width=True,
        config={
            "displaylogo":
                False
        }
    )


    number_of_windows = len(
        window_dates
    )


    if len(frequencies) > 1:

        frequency_resolution = (
            frequencies[
                1
            ]
            - frequencies[
                0
            ]
        )

    else:

        frequency_resolution = float(
            "nan"
        )


    metric_col1, metric_col2 = st.columns(
        2
    )


    metric_col1.metric(
        "Analysis windows",
        number_of_windows
    )


    metric_col2.metric(
        "Frequency resolution",
        f"{frequency_resolution:.2f} cycles/year"
    )


    st.info(
        "A frequency near 1 cycle per year corresponds to an "
        "annual reservoir pattern. Higher frequencies represent "
        "shorter recurring cycles."
    )