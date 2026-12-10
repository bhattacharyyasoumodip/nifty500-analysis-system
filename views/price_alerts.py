import streamlit as st


def render(df):
    """
    Display the price monitoring and alerts page.
    """

    st.subheader("Price Alerts")

    st.info(
        "Price monitoring will be connected "
        "after the market-data engine."
    )
  
