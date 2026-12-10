import streamlit as st
import pandas as pd
import requests

from io import StringIO


# ============================================
# NSE INDEX DATA SOURCES
# ============================================

URLS = {
    "Nifty 500":
        "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv",

    "Nifty 100":
        "https://www.niftyindices.com/IndexConstituent/ind_nifty100list.csv",

    "Nifty Midcap 150":
        "https://www.niftyindices.com/IndexConstituent/ind_niftymidcap150list.csv",

    "Nifty Smallcap 250":
        "https://www.niftyindices.com/IndexConstituent/ind_niftysmallcap250list.csv"
}


HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://www.niftyindices.com/"
}


# ============================================
# DOWNLOAD INDEX DATA
# ============================================

@st.cache_data(ttl=3600)
def download_index(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=25
    )

    response.raise_for_status()

    df = pd.read_csv(
        StringIO(
            response.content.decode("utf-8-sig")
        )
    )

    df.columns = df.columns.str.strip()

    return df


# ============================================
# IDENTIFY NSE COLUMNS
# ============================================

def find_column(df, names):

    for name in names:

        for col in df.columns:

            if col.lower().strip() == name.lower():

                return col

    return None


# ============================================
# PREPARE STOCK DATA
# ============================================

def prepare_index(df):

    symbol_col = find_column(
        df,
        ["Symbol"]
    )

    company_col = find_column(
        df,
        ["Company Name", "Company"]
    )

    industry_col = find_column(
        df,
        ["Industry", "Basic Industry", "Sector"]
    )

    if symbol_col is None:

        raise ValueError(
            "NSE Symbol column not found."
        )

    result = pd.DataFrame()

    result["Symbol"] = (
        df[symbol_col]
        .astype(str)
        .str.strip()
    )

    result["Company"] = (

        df[company_col].astype(str).str.strip()

        if company_col

        else result["Symbol"]

    )

    result["Sector"] = (

        df[industry_col].astype(str).str.strip()

        if industry_col

        else "Not classified"

    )

    result = result[
        result["Symbol"].notna()
        & (result["Symbol"] != "")
        & (result["Symbol"].str.lower() != "nan")
    ]

    return result.drop_duplicates("Symbol")


# ============================================
# LOAD COMPLETE NIFTY 500 UNIVERSE
# ============================================

@st.cache_data(ttl=3600)
def load_universe():

    master_raw = download_index(
        URLS["Nifty 500"]
    )

    master = prepare_index(master_raw)

    groups = {}

    index_names = [
        "Nifty 100",
        "Nifty Midcap 150",
        "Nifty Smallcap 250"
    ]

    for index_name in index_names:

        raw = download_index(
            URLS[index_name]
        )

        groups[index_name] = set(
            prepare_index(raw)["Symbol"]
        )

    master["Market Cap Group"] = "Unclassified"

    master.loc[
        master["Symbol"].isin(
            groups["Nifty 100"]
        ),
        "Market Cap Group"
    ] = "Large Cap"

    master.loc[
        master["Symbol"].isin(
            groups["Nifty Midcap 150"]
        ),
        "Market Cap Group"
    ] = "Mid Cap"

    master.loc[
        master["Symbol"].isin(
            groups["Nifty Smallcap 250"]
        ),
        "Market Cap Group"
    ] = "Small Cap"

    return master, groups
