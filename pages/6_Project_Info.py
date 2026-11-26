import streamlit as st


st.title("Project Information")

st.write(
    """
    ReservoirScope is an interactive data analytics and forecasting
    application developed for the IND320 – Data to Decision course.

    The project combines Norwegian reservoir statistics with electricity
    transmission, historical weather, geographical analysis, anomaly
    detection, correlation analysis, and reservoir forecasting.
    """
)


st.header("Project Objective")

st.write(
    """
    The purpose of ReservoirScope is to make Norwegian reservoir data
    easier to explore and analyse by combining several relevant data
    sources in one interactive Streamlit application.

    The application supports exploratory analysis, geographical
    visualisation, weather analysis, correlation analysis, and
    configurable short-term reservoir forecasting.
    """
)


st.header("Data Sources")

st.markdown(
    """
    - **NVE Magasinstatistikk API** – reservoir filling levels,
      capacity, stored energy, previous-week filling level, and
      weekly changes

    - **ENTSO-E Transparency Platform** – cross-border
      electricity-transmission data

    - **Open-Meteo ERA5** – historical temperature and precipitation

    - **Norges Bank** – EUR/NOK and USD/NOK exchange rates
    """
)


st.header("Main Features")

st.markdown(
    """
    - Retrieve reservoir statistics directly from the NVE API
    - Explore EL, NO, and VASS reservoir regions
    - Visualise reservoir measurements interactively with Plotly
    - Explore Norwegian cross-border electricity transmission
    - Display NVE GeoJSON regions on an interactive map
    - Display saved weather observations geographically where available
    - Reuse selected areas and timeframes between pages using
      `st.session_state`
    - Analyse seasonal reservoir behaviour using STL decomposition
    - Explore frequency behaviour using spectrograms
    - Analyse temperature and precipitation using DCT-based
      seasonally adjusted variation and robust SPC
    - Detect weather anomalies using Local Outlier Factor
    - Explore sliding-window correlation between reservoir filling
      and weather variables
    - Forecast future reservoir filling using River
    - Configure training history, lag count, and forecast horizon
    - Include optional weather and exchange-rate scenario variables
    - Display forecasts using interactive and animated Plotly charts
    """
)


st.header("Application Structure")

st.markdown(
    """
    ReservoirScope is organised into the following navigation groups:

    **Overview**
    - Home
    - Interactive Map
    - Reservoir Data

    **Exploration**
    - Reservoir Visualisation
    - Electricity Transmission
    - Seasonal Analysis

    **Data Quality & Relationships**
    - Weather Analysis
    - Weather & Reservoir Correlation

    **Prediction**
    - Reservoir Forecasting

    **Project**
    - Project Information
    """
)


st.header("Interactive Map")

st.write(
    """
    The Interactive Map uses NVE GeoJSON polygons for Norwegian
    electricity areas and water regions.

    Users can switch between geographical area categories, temperature,
    and precipitation views. Area selections are made directly by
    clicking regions on the map.

    Saved ERA5 weather observations are currently available for NO3.
    Temperature and precipitation values for NO3 are calculated directly
    from the saved local weather data for the selected timeframe.
    Regions without saved weather observations are reported as having
    no observations rather than being assigned estimated values.

    The selected region and map timeframe are stored using
    `st.session_state`, allowing the same selections to be reused on
    other pages such as Reservoir Forecasting.
    """
)


st.header("Weather Analysis")

st.write(
    """
    Historical temperature and precipitation observations are obtained
    from the Open-Meteo Historical Weather API using the ERA5 model.

    The Weather Analysis page allows the user to select geographical
    settings and analyse either temperature or precipitation.

    DCT-based seasonally adjusted variation and robust Statistical
    Process Control methods are used to explore unusual weather
    behaviour. Local Outlier Factor is also available for detecting
    observations with unusual local density.

    The weather-download workflow uses coordinate pooling together with
    retry and backoff handling to reduce the impact of API rate limits.
    """
)


st.header("Correlation Analysis")

st.write(
    """
    The Weather & Reservoir Correlation page compares weekly
    meteorological variables with reservoir filling using
    sliding-window correlation.

    The user can select temperature or precipitation and adjust both
    the lag and rolling-window length to explore how the strength and
    direction of the relationship change over time.

    Positive lag values shift the weather variable earlier relative to
    reservoir filling, allowing delayed relationships to be explored.
    """
)


st.header("Reservoir Forecasting")

st.write(
    """
    Reservoir forecasting is implemented using the River
    machine-learning framework.

    The default model uses lagged reservoir filling levels together with
    annual week-of-year seasonality represented by sine and cosine
    features.

    The tested default settings are:

    - 260 weeks of training history
    - 8 lag features
    - annual week-of-year seasonality
    - 12-week forecast horizon

    Optional temperature, precipitation, EUR/NOK, and USD/NOK variables
    can also be included as exogenous scenario inputs.

    Historical external variables are used during model training.
    Future scenario values are supplied by the user and held constant
    across the selected forecast horizon.

    Forecasts are generated recursively, meaning that earlier predicted
    reservoir levels can be used as lag features when predicting later
    weeks.
    """
)


st.header("Model Evaluation")

st.write(
    """
    Forecast configurations were evaluated using both Mean Absolute Error
    (MAE) and Root Mean Squared Error (RMSE).

    Different training-history lengths and lag configurations were tested,
    and the selected configuration was evaluated across several historical
    periods to reduce dependence on a single favourable holdout period.

    Weather and exchange-rate variables were also tested during model
    development. They did not consistently improve forecasting accuracy,
    so the seasonal lag-based model remains the default configuration.
    """
)


st.header("Timezone Handling")

st.write(
    """
    Open-Meteo and ENTSO-E observations can contain sub-daily timestamps.

    These timestamps are handled as timezone-aware values and converted
    to Europe/Oslo before Norwegian dates and ISO weeks are calculated.

    This accounts for CET, CEST, and daylight-saving-time transitions.

    Higher-frequency datasets are then aggregated to weekly resolution
    before being aligned with weekly NVE reservoir observations.
    """
)


st.header("Technologies Used")

st.markdown(
    """
    - **Python**
    - **Pandas**
    - **NumPy**
    - **Streamlit**
    - **Plotly**
    - **GeoPandas**
    - **River**
    - **scikit-learn**
    - **statsmodels**
    - **SciPy**
    - **Requests**
    - **MongoDB**
    - **Jupyter Notebook**
    - **Git and GitHub**
    """
)


st.header("Performance and Reliability")

st.write(
    """
    Streamlit caching is used for data that would otherwise need to be
    repeatedly downloaded, loaded, or processed.

    Saved weather data are reused where available to avoid unnecessary
    API requests.

    User-friendly error handling is included for external API requests,
    data loading, and forecasting operations.
    """
)


st.header("Project Repository")

st.markdown(
    "[View ReservoirScope on GitHub]"
    "(https://github.com/Zawaril/ReservoirScope)"
)


st.header("Live Application")

st.markdown(
    "[Open ReservoirScope]"
    "(https://reservoirscope.streamlit.app/)"
)