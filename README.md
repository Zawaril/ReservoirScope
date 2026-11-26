# ReservoirScope

ReservoirScope is an interactive data analytics and forecasting application for exploring Norwegian reservoir filling levels together with electricity transmission, historical weather, geographical regions, anomaly detection, correlation analysis, and short-term reservoir forecasts.

The project was developed as part of **IND320 – Data to Decision** at the Norwegian University of Life Sciences (NMBU).

## Live Application

**Streamlit:** https://reservoirscope.streamlit.app/

**GitHub:** https://github.com/Zawaril/ReservoirScope

## Main Features

ReservoirScope combines several Norwegian and European data sources in one Streamlit application.

The application supports:

- direct retrieval of Norwegian reservoir statistics from the NVE Magasinstatistikk API
- exploration of EL, NO, and VASS reservoir regions
- interactive reservoir time-series visualisation
- cross-border electricity-transmission analysis using ENTSO-E data
- interactive GeoJSON maps for Norwegian electricity and reservoir regions
- saved ERA5 weather observations for geographical weather visualisation
- temperature and precipitation analysis
- DCT-based seasonally adjusted variation and robust SPC boundaries
- Local Outlier Factor anomaly detection
- STL decomposition of reservoir filling levels
- spectrogram-based frequency analysis
- sliding-window correlation between weather and reservoir filling
- configurable River-based reservoir forecasting
- optional weather and exchange-rate scenario variables
- EUR/NOK and USD/NOK data from Norges Bank
- shared selections between Streamlit pages using `st.session_state`
- interactive Plotly visualisations and forecast animation
- Streamlit caching and user-friendly error handling

## Data Sources

### NVE Magasinstatistikk

Reservoir statistics are retrieved directly from the NVE Magasinstatistikk API.

The main reservoir variables include:

- filling level
- reservoir capacity
- stored energy
- previous-week filling level
- weekly change in filling level

The application supports the following NVE area types:

- **EL** – electricity bidding areas
- **NO** – national level
- **VASS** – broader reservoir regions

### ENTSO-E

Cross-border physical electricity-flow data are obtained from the ENTSO-E Transparency Platform.

The Streamlit transmission page currently analyses electricity exchanged between the Norwegian **NO2 bidding zone and the Netherlands**.

The observations are stored at 15-minute resolution. For yearly energy calculations, physical-flow values in MW are multiplied by 0.25 hours to obtain MWh.

### Open-Meteo ERA5

Historical temperature and precipitation observations are obtained from the Open-Meteo Historical Weather API using ERA5 data.

Geographical sampling is used to represent Norwegian electricity and reservoir regions.

Weather observations are used for:

- geographical weather exploration
- anomaly detection
- weather-reservoir correlation
- exploratory forecasting scenarios

For the Interactive Map, saved 2024 ERA5 observations are currently available for **NO3**. Temperature and precipitation are calculated from these saved observations for the selected period. Regions without saved observations are reported as having no observations rather than being assigned estimated values.

### Norges Bank

EUR/NOK and USD/NOK exchange rates are retrieved from the Norges Bank API.

Daily exchange rates are aggregated to weekly resolution before being aligned with weekly reservoir observations.

## Streamlit Application Structure

ReservoirScope is organised into logical navigation groups.

```text
ReservoirScope
├── Overview
│   ├── Home
│   ├── Interactive Map
│   └── Reservoir Data
│
├── Exploration
│   ├── Reservoir Visualisation
│   ├── Electricity Transmission
│   └── Seasonal Analysis
│
├── Data Quality & Relationships
│   ├── Weather Analysis
│   └── Weather & Reservoir Correlation
│
├── Prediction
│   └── Reservoir Forecasting
│
└── Project
    └── Project Information
```

## Interactive Map

The Interactive Map combines GeoJSON geographical regions with reservoir-area information and saved weather observations.

Users can:

- switch between electricity areas and water regions
- colour regions by area category
- explore temperature or precipitation where saved observations are available
- select a weather timeframe
- click a geographical region
- reuse the selected region on other application pages

Shared selections are stored using `st.session_state`.

Saved weather observations are currently available for NO3. Other regions display **No observations** when weather colouring is selected.

## Reservoir Data

Reservoir data are retrieved directly from NVE rather than from a local static CSV file.

The Reservoir Data page provides:

- EL, NO, and VASS area selection
- date-range filtering
- access to the imported NVE dataset
- compact sparkline summaries for each reservoir measurement
- comparison between reservoir areas

The main measurements include:

- filling level
- capacity
- stored energy
- previous-week filling level
- weekly change in filling level

## Reservoir Visualisation

The Reservoir Visualisation page provides interactive Plotly time-series analysis.

Users can:

- choose an NVE area type
- select individual reservoir variables
- compare all available areas
- select a month range
- compare several reservoir variables using normalised values
- zoom and explore observations interactively

## Electricity Transmission

The Electricity Transmission page explores electricity exchange between NO2 and the Netherlands.

The page includes:

- yearly import and export totals
- total transmitted energy in MWh
- monthly physical-flow time series
- selectable months
- interactive Plotly visualisations

The ENTSO-E dataset is processed using Spark and Cassandra before the relevant data are transferred to MongoDB for use in Streamlit.

## Seasonal Analysis

Reservoir filling levels are analysed using two complementary time-series techniques.

### STL Decomposition

STL decomposition separates reservoir filling into:

- observed values
- long-term trend
- seasonal variation
- residual variation

A 52-week period is used to approximate annual reservoir seasonality.

The user can interactively adjust:

- seasonal smoothing
- trend smoothing
- robust fitting

### Spectrogram Analysis

Spectrogram analysis is used to examine how recurring reservoir patterns change over time.

Users can adjust:

- analysis-window length
- window overlap

Frequency is expressed in cycles per year. A frequency near one cycle per year corresponds approximately to an annual reservoir pattern.

## Weather Analysis

The Weather Analysis page allows users to select either:

- temperature
- precipitation

Weather observations are downloaded from Open-Meteo ERA5 using geographical coordinate samples.

API requests are processed in batches with retry handling to reduce problems caused by rate limits.

The selected weather property can be analysed using two approaches.

### DCT, SATV and Robust SPC

A Discrete Cosine Transform is used to separate lower-frequency behaviour from shorter-term variation.

Robust Statistical Process Control boundaries are calculated using the median and median absolute deviation.

The visualisation shows:

- the observed weather series
- upper SPC boundary
- lower SPC boundary
- flagged observations

### Local Outlier Factor

Local Outlier Factor is used as a density-based anomaly-detection method.

The model uses both:

- the current weather value
- its hour-to-hour change

Users can adjust the expected anomaly proportion and number of neighbours and inspect detected anomalies interactively.

## Weather and Reservoir Correlation

Reservoir filling levels are compared with meteorological variables using sliding-window correlation.

Users can adjust:

- geographical area
- weather property
- lag
- rolling-window length

Positive lag values shift the weather variable earlier relative to reservoir filling, allowing delayed relationships to be explored.

The project investigates several lag and window combinations because the strength and direction of weather-reservoir relationships can vary over time.

Correlation is treated as exploratory evidence and not as proof that a variable will improve forecasting accuracy.

## Reservoir Forecasting

Reservoir forecasting is implemented using the River machine-learning framework.

The model uses online linear regression with:

- lagged reservoir filling levels
- annual cyclical week-of-year features
- configurable training history
- configurable lag count
- configurable forecast horizon

The tested default configuration is:

```text
Training history: 260 weeks
Lag features: 8
Forecast horizon: 12 weeks
Annual seasonality: enabled
```

Model configurations were evaluated using:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)

The selected configuration was also evaluated across several historical periods to reduce dependence on a single favourable holdout period.

### Recursive Forecasting

Forecasts are generated recursively.

After predicting one future week, that predicted value is added to the reservoir history and may therefore be used as a lag feature when predicting subsequent weeks.

## Optional Exogenous Forecast Variables

The forecasting model can optionally include:

- temperature
- precipitation
- EUR/NOK
- USD/NOK

Historical values are used during model training.

Because future values of these external variables are unknown, the Streamlit interface allows users to provide future scenario assumptions. The supplied value is held constant across the selected forecast horizon.

Weather and exchange-rate variables did not consistently improve forecasting accuracy during model-development experiments. The seasonal lag-based model therefore remains the default configuration.

Weather-based forecasting should currently be interpreted primarily as an **NO3 scenario**, because the historical forecasting weather dataset available in the project is based on NO3 observations.

## Forecast Visualisation

Forecast results are presented using Plotly.

The forecasting page includes:

- latest observed filling level
- end-of-horizon forecast
- total forecast change
- interactive historical and forecast chart
- animated multi-week forecast
- forecast-value table
- summary of selected model inputs

## Timezone Handling

The integrated datasets use different temporal resolutions and timezone conventions.

Open-Meteo and ENTSO-E observations may contain sub-daily timestamps.

These timestamps are handled as timezone-aware values and converted to `Europe/Oslo` before Norwegian calendar dates and ISO weeks are calculated.

This accounts for:

- CET
- CEST
- daylight-saving-time transitions
- observations close to midnight that may belong to another Norwegian date or ISO week

Higher-frequency observations are subsequently aggregated to weekly resolution so they can be aligned with NVE Magasinstatistikk.

Norges Bank exchange rates are date-based and are aggregated from daily to weekly values.

## Technologies

The project uses:

- Python
- Pandas
- NumPy
- Streamlit
- Plotly
- GeoPandas
- River
- scikit-learn
- statsmodels
- SciPy
- Requests
- PyArrow / Parquet
- MongoDB
- Spark
- Cassandra
- Git
- GitHub
- Jupyter Notebook

## Project Structure

The main project components include:

```text
ReservoirScope/
├── app.py
├── home.py
├── nve_api.py
├── forecasting.py
├── requirements.txt
├── README.md
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   ├── geographical data
│   ├── sampled coordinates
│   └── processed weather data
│
├── notebooks/
│   ├── previous compulsory-assignment notebooks
│   └── ReservoirScope_CA4.ipynb
│
└── pages/
    ├── Reservoir Data
    ├── Interactive Map
    ├── Reservoir Visualisation
    ├── Electricity Transmission
    ├── Seasonal Analysis
    ├── Weather Analysis
    ├── Project Information
    ├── Weather & Reservoir Correlation
    └── Reservoir Forecasting
```

Exact page filenames contain numerical prefixes used for project organisation.

## Performance and Reliability

Streamlit caching is used for data that would otherwise need to be repeatedly downloaded, loaded, or processed.

Saved weather observations are reused where appropriate to reduce unnecessary API requests.

Error handling is included for external data sources and forecasting operations so failures can be presented as readable Streamlit messages rather than raw technical exceptions.

Examples include:

- NVE API failures
- Open-Meteo API failures
- Norges Bank API failures
- invalid forecasting settings
- missing data for selected regions
- unavailable weather observations

## Running the Project Locally

Clone the repository:

```bash
git clone https://github.com/Zawaril/ReservoirScope.git
cd ReservoirScope
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the Streamlit application:

```bash
streamlit run app.py
```

## Development Workflow

Development for the compulsory project assignments was performed using separate Git branches so that new functionality could be developed and reviewed before merging.

Part 4 extends ReservoirScope with:

- improved application navigation
- shared Streamlit session state
- interactive GeoJSON mapping
- fully interactive Plotly visualisations
- weather-property selection
- sliding-window correlation
- River-based reservoir forecasting
- annual cyclical seasonality
- optional exogenous forecasting scenarios
- Norges Bank exchange-rate integration
- forecast animation
- additional caching and error handling

## Author

**Jawaril Munshad Abedin**  
MSc Data Science  
Norwegian University of Life Sciences (NMBU)