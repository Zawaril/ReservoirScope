import streamlit as st


st.title("ReservoirScope")

st.subheader(
    "Interactive Reservoir Analytics and Forecasting"
)

st.write(
    """
    ReservoirScope is an interactive Streamlit application for
    exploring Norwegian reservoir statistics, electricity transmission,
    historical weather, geographical patterns, and short-term reservoir
    forecasts.

    The application combines data from the NVE Magasinstatistikk API,
    ENTSO-E Transparency Platform, Open-Meteo ERA5, and Norges Bank
    with interactive visualisation and analytical tools.

    Use the sidebar to explore reservoir data, geographical regions,
    seasonal patterns, weather anomalies, correlation analysis,
    electricity transmission, and reservoir forecasting.
    """
)


st.divider()


col1, col2, col3 = st.columns(
    3
)


with col1:

    st.markdown(
        "#### Explore"
    )

    st.write(
        """
        Inspect reservoir measurements, geographical regions,
        electricity transmission, and seasonal behaviour.
        """
    )


with col2:

    st.markdown(
        "#### Analyse"
    )

    st.write(
        """
        Investigate weather anomalies and relationships between
        temperature, precipitation, and reservoir filling.
        """
    )


with col3:

    st.markdown(
        "#### Forecast"
    )

    st.write(
        """
        Generate configurable short-term reservoir forecasts
        using lagged observations, seasonality, and optional
        external scenario variables.
        """
    )


st.divider()


st.caption(
    "IND320 – Data to Decision · Compulsory Project Work"
)