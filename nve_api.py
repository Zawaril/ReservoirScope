import pandas as pd
import requests
import streamlit as st


@st.cache_data(show_spinner=False)
def load_nve_data():
    """
    Load and prepare public reservoir statistics from the
    NVE Magasinstatistikk API.
    """

    url = (
        "https://biapi.nve.no/magasinstatistikk/"
        "api/Magasinstatistikk/HentOffentligData"
    )

    response = requests.get(
        url,
        timeout=30
    )

    response.raise_for_status()

    reservoirs_df = pd.DataFrame(
        response.json()
    )


    column_names = {
        "dato_Id":
            "date",

        "omrType":
            "area_type",

        "omrnr":
            "area_number",

        "iso_aar":
            "year",

        "iso_uke":
            "week",

        "fyllingsgrad":
            "fill_level",

        "kapasitet_TWh":
            "capacity_TWh",

        "fylling_TWh":
            "stored_energy_TWh",

        "neste_Publiseringsdato":
            "next_publication_date",

        "fyllingsgrad_forrige_uke":
            "previous_week_fill_level",

        "endring_fyllingsgrad":
            "change_in_fill_level"
    }


    reservoirs_df = reservoirs_df.rename(
        columns=column_names
    )


    reservoirs_df[
        "date"
    ] = pd.to_datetime(
        reservoirs_df[
            "date"
        ],
        errors="coerce"
    )


    reservoirs_df[
        "next_publication_date"
    ] = (
        reservoirs_df[
            "next_publication_date"
        ]
        .replace(
            "0001-01-01T00:00:00",
            pd.NA
        )
    )


    reservoirs_df[
        "next_publication_date"
    ] = pd.to_datetime(
        reservoirs_df[
            "next_publication_date"
        ],
        errors="coerce"
    )


    return reservoirs_df