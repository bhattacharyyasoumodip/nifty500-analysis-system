import pandas as pd


def save_stock_prices(supabase, df):
    """
    Insert or update the latest price for each stock.

    The database uses user_id and symbol as the
    conflict key, allowing one latest price per stock
    for each authenticated user.
    """

    if df.empty:
        return 0

    required_columns = [
        "symbol",
        "trade_date",
        "close"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Required price column missing: {column}"
            )

    optional_columns = [
        "open",
        "high",
        "low",
        "volume",
        "source"
    ]

    columns = required_columns + [
        column
        for column in optional_columns
        if column in df.columns
    ]

    db_df = df[columns].copy()

    db_df["symbol"] = (
        db_df["symbol"]
        .astype(str)
        .str.strip()
    )

    db_df = db_df.drop_duplicates(
        subset=["symbol"],
        keep="last"
    )

    # Convert dates to database-compatible strings.
    db_df["trade_date"] = (
        pd.to_datetime(db_df["trade_date"])
        .dt.strftime("%Y-%m-%d")
    )

    # Convert pandas missing values to None.
    db_df = db_df.astype(object).where(
        pd.notna(db_df),
        None
    )

    records = db_df.to_dict(orient="records")

    batch_size = 100

    for i in range(0, len(records), batch_size):

        batch = records[i:i + batch_size]

        (
            supabase
            .table("stock_prices")
            .upsert(
                batch,
                on_conflict="user_id,symbol"
            )
            .execute()
        )

    return len(records)


def load_stock_prices(supabase):
    """
    Load the authenticated user's latest stock prices.
    """

    response = (
        supabase
        .table("stock_prices")
        .select(
            "symbol, trade_date, open, high, low, "
            "close, volume, source, fetched_at"
        )
        .order("symbol")
        .execute()
    )

    records = response.data or []

    return pd.DataFrame(records)
