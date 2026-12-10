def calculate_percentage_distance(current_price, target_price):
    """
    Calculate percentage distance between current price
    and a support or resistance level.

    Returns None if either price is invalid.
    """

    if current_price is None or target_price is None:
        return None

    if target_price <= 0:
        return None

    distance = (
        abs(current_price - target_price)
        / target_price
    ) * 100

    return round(distance, 2)


def format_price(price):
    """
    Format a stock price in Indian number style.
    """

    if price is None:
        return "N/A"

    return f"₹{price:,.2f}"
