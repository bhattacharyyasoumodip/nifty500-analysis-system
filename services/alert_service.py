import pandas as pd


def evaluate_price_levels(
    prices_df,
    levels_df,
    tolerance_pct
):
    """
    Compare latest closing prices with support
    and resistance levels.

    Expected prices_df columns:
        symbol, close

    Expected levels_df columns:
        symbol, level_type, level_price

    level_type:
        Support or Resistance

    tolerance_pct:
        Maximum percentage distance for a Near alert.
    """

    if prices_df.empty or levels_df.empty:
        return pd.DataFrame()

    if tolerance_pct < 0:
        raise ValueError(
            "Tolerance cannot be negative."
        )

    merged = prices_df.merge(
        levels_df,
        on="symbol",
        how="inner"
    )

    merged["close"] = pd.to_numeric(
        merged["close"],
        errors="coerce"
    )

    merged["level_price"] = pd.to_numeric(
        merged["level_price"],
        errors="coerce"
    )

    merged = merged.dropna(
        subset=["close", "level_price"]
    )

    merged = merged[
        (merged["close"] > 0)
        & (merged["level_price"] > 0)
    ].copy()

    merged["distance_pct"] = (
        (
            merged["close"] - merged["level_price"]
        ).abs()
        / merged["level_price"]
    ) * 100

    def get_status(row):

        level_type = str(
            row["level_type"]
        ).strip().lower()

        price = row["close"]
        level = row["level_price"]
        distance = row["distance_pct"]

        if level_type == "support":

            if price < level:
                return "Support Broken"

            if distance <= tolerance_pct:
                return "Near Support"

        elif level_type == "resistance":

            if price > level:
                return "Resistance Crossed"

            if distance <= tolerance_pct:
                return "Near Resistance"

        return "Not Near"

    merged["status"] = merged.apply(
        get_status,
        axis=1
    )

    merged["distance_pct"] = merged[
        "distance_pct"
    ].round(2)

    return merged
