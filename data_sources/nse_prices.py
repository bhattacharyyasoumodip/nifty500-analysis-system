import io
import zipfile

import pandas as pd
import requests


HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://www.nseindia.com/"
}


def download_bhavcopy(url):
    """
    Download an NSE daily Bhavcopy ZIP file
    and read its CSV content.
    """

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=60
    )

    response.raise_for_status()

    try:
        with zipfile.ZipFile(
            io.BytesIO(response.content)
        ) as archive:

            csv_files = [
                name for name in archive.namelist()
                if name.lower().endswith(".csv")
            ]

            if not csv_files:
                raise ValueError(
                    "No CSV file found inside NSE ZIP."
                )

            with archive.open(csv_files[0]) as file:
                df = pd.read_csv(file)

    except zipfile.BadZipFile:
        raise ValueError(
            "Downloaded file is not a valid ZIP archive."
        )

    df.columns = (
        df.columns
        .str.strip()
        .str.replace("\ufeff", "", regex=False)
    )

    return df


def prepare_bhavcopy(df):
    """
    Convert NSE UDiFF Bhavcopy columns into
    the standard format used by this application.
    """

    column_aliases = {
        "symbol": ["TckrSymb", "SYMBOL"],
        "series": ["SctySrs", "SERIES"],
        "trade_date": ["TradDt", "DATE1"],
        "open": ["OpnPric", "OPEN_PRICE"],
        "high": ["HghPric", "HIGH_PRICE"],
        "low": ["LwPric", "LOW_PRICE"],
        "close": ["ClsPric", "CLOSE_PRICE"],
        "volume": ["TtlTradgVol", "TTL_TRD_QNTY"]
    }

    actual_columns = {}

    for standard_name, aliases in column_aliases.items():

        for alias in aliases:

            if alias in df.columns:
                actual_columns[standard_name] = alias
                break

        if standard_name not in actual_columns:
            raise ValueError(
                f"NSE Bhavcopy column not found: "
                f"{standard_name}"
            )

    result = pd.DataFrame()

    for standard_name, actual_name in actual_columns.items():
        result[standard_name] = df[actual_name]

    # Keep ordinary NSE equity shares only.
    result["series"] = (
        result["series"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    result = result[
        result["series"] == "EQ"
    ].copy()

    result["symbol"] = (
        result["symbol"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    result["trade_date"] = pd.to_datetime(
        result["trade_date"],
        errors="coerce",
        dayfirst=True
    ).dt.date

    price_columns = [
        "open",
        "high",
        "low",
        "close",
        "volume"
    ]

    for column in price_columns:
        result[column] = pd.to_numeric(
            result[column],
            errors="coerce"
        )

    result = result.dropna(
        subset=["symbol", "trade_date", "close"]
    )

    result = result[
        result["close"] > 0
    ]

    result["source"] = "NSE Bhavcopy"

    return result[
        [
            "symbol",
            "trade_date",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "source"
        ]
    ].drop_duplicates(
        subset=["symbol"],
        keep="last"
    )


def fetch_nse_daily_prices(url):
    """
    Download and prepare NSE daily equity prices.
    """

    raw_data = download_bhavcopy(url)

    prices = prepare_bhavcopy(raw_data)

    if prices.empty:
        raise ValueError(
            "No valid equity price records found."
        )

    return prices
