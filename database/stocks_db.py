import pandas as pd


def load_stocks_from_supabase(supabase):
    """
    Load the Nifty 500 stock records from Supabase.
    """

    response = (
        supabase
        .table("stocks")
        .select(
            "symbol, company_name, sector, market_cap_group"
        )
        .order("symbol")
        .execute()
    )

    records = response.data or []

    if not records:
        return pd.DataFrame(
            columns=[
                "Symbol",
                "Company",
                "Sector",
                "Market Cap Group"
            ]
        )

    df = pd.DataFrame(records)

    df = df.rename(columns={
        "symbol": "Symbol",
        "company_name": "Company",
        "sector": "Sector",
        "market_cap_group": "Market Cap Group"
    })

    return df


def save_stocks_to_supabase(supabase, df):
    """
    Save or update stock records in Supabase.
    Uses symbol as the unique conflict key.
    """

    if df.empty:
        return 0

    db_df = df.rename(columns={
        "Symbol": "symbol",
        "Company": "company_name",
        "Sector": "sector",
        "Market Cap Group": "market_cap_group"
    })

    required_columns = [
        "symbol",
        "company_name",
        "sector",
        "market_cap_group"
    ]

    db_df = db_df[required_columns].copy()

    # Convert missing values to database-compatible nulls.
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
            .table("stocks")
            .upsert(
                batch,
                on_conflict="symbol"
            )
            .execute()
        )

    return len(records)
