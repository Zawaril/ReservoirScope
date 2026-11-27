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

    Use the sidebar to navigate through the five sections:
    Overview, Exploration, Data Quality & Relationships,
    Prediction, and Project.
    """
)


st.divider()


col1, col2, col3 = st.columns(
    3
)


with col1:

    st.markdown(
        "#### Overview"
    )

    st.write(
        """
        Start with the interactive map and inspect
        the underlying Norwegian reservoir dataset.
        """
    )


with col2:

    st.markdown(
        "#### Exploration"
    )

    st.write(
        """
        Explore reservoir visualisations, electricity
        transmission, seasonal behaviour, and frequency patterns.
        """
    )


with col3:

    st.markdown(
        "#### Data Quality & Relationships"
    )

    st.write(
        """
        Analyse weather anomalies and investigate relationships
        between temperature, precipitation, and reservoir filling.
        """
    )


col4, col5 = st.columns(
    2
)


with col4:

    st.markdown(
        "#### Prediction"
    )

    st.write(
        """
        Generate configurable short-term reservoir forecasts
        using lagged observations, annual seasonality, and
        optional external scenario variables.
        """
    )


with col5:

    st.markdown(
        "#### Project"
    )

    st.write(
        """
        Review the project methodology, data sources,
        forecasting approach, technologies, and implementation.
        """
    )


st.divider()


st.caption(
    "IND320 – Data to Decision · Compulsory Project Work"
)