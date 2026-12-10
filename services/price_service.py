import pandas as pd

from database.prices_db import (
    save_stock_prices,
    load_stock_prices
)


def update_daily_prices(supabase, price_data):
    """
    Save the latest available daily stock prices
    into the Supabase stock_prices table.
    """

    if price_data is None or price_data.empty:
        raise ValueError(
            "No stock price data was received."
        )

    required_columns = [
        "symbol",
        "trade_date",
        "close"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in price_data.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required columns: "
            + ", ".join(missing_columns)
        )

    prices = price_data.copy()

    prices["symbol"] = (
        prices["symbol"]
        .astype(str)
        .str.strip()
    )

    prices["close"] = pd.to_numeric(
        prices["close"],
        errors="coerce"
    )

    prices = prices.dropna(
        subset=["symbol", "close"]
    )

    if prices.empty:
        raise ValueError(
            "No valid stock prices were found."
        )

    saved_count = save_stock_prices(
        supabase,
        prices
    )

    return saved_count


def get_latest_prices(supabase):
    """
    Retrieve the latest saved prices.
    """

    return load_stock_prices(supabase)
