import streamlit as st

from data_sources.nifty_indices import load_universe
from database.stocks_db import save_stocks_to_supabase


def synchronize_stocks(supabase):
    """
    Download the latest Nifty index constituents
    and synchronize the stock universe with Supabase.
    """

    with st.spinner(
        "Downloading official NSE stock data..."
    ):

        universe, groups = load_universe()

    with st.spinner(
        "Saving stock records to Supabase..."
    ):

        saved_count = save_stocks_to_supabase(
            supabase,
            universe
        )

    # Update application session data.
    st.session_state.universe = universe

    st.session_state.group_counts = {
        name: len(symbols)
        for name, symbols in groups.items()
    }

    st.session_state.flash_message = (
        f"Successfully synchronized {saved_count} "
        "stocks with Supabase."
    )

    return saved_count
