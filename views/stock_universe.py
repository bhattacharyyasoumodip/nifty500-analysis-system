import streamlit as st

from services.universe_service import synchronize_stocks


def render(df, supabase):
    """
    Display and manage the Nifty 500 stock universe.
    """

    st.subheader("Nifty 500 Master Stock Universe")

    st.caption(
        f"Total stocks in database: {len(df)}"
    )

    st.info(
        "Your stock universe is connected to Supabase."
    )

    if st.button(
        "🔄 Refresh Official NSE Data and Sync Database"
    ):

        try:

            synchronize_stocks(supabase)

            st.rerun()

        except Exception as error:

            st.error("Synchronization failed.")

            st.code(str(error))

    st.divider()

    # Search
    search = st.text_input(
        "🔎 Search company or NSE symbol"
    )

    # Market cap filter
    cap_options = [
        "All",
        "Large Cap",
        "Mid Cap",
        "Small Cap",
        "Unclassified"
    ]

    selected_cap = st.selectbox(
        "Market Capitalization",
        cap_options
    )

    # Sector filter
    sectors = [
        "All"
    ] + sorted(
        df["Sector"]
        .fillna("Not classified")
        .unique()
        .tolist()
    )

    selected_sector = st.selectbox(
        "Sector / Industry",
        sectors
    )

    # Analysis status filter
    analysis_filter = st.selectbox(
        "Chart Analysis Status",
        [
            "All",
            "Not Analyzed",
            "Analyzed"
        ]
    )

    filtered = df.copy()

    # Apply search
    if search:

        filtered = filtered[
            filtered["Symbol"].str.contains(
                search,
                case=False,
                na=False
            )
            |
            filtered["Company"].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    # Apply market cap filter
    if selected_cap != "All":

        filtered = filtered[
            filtered["Market Cap Group"] == selected_cap
        ]

    # Apply sector filter
    if selected_sector != "All":

        filtered = filtered[
            filtered["Sector"] == selected_sector
        ]

    # Add analysis status
    filtered["Analyzed"] = filtered["Symbol"].map(
        lambda symbol:
        st.session_state.analysis_status.get(
            symbol,
            False
        )
    )

    # Apply analysis filter
    if analysis_filter == "Analyzed":

        filtered = filtered[
            filtered["Analyzed"]
        ]

    elif analysis_filter == "Not Analyzed":

        filtered = filtered[
            ~filtered["Analyzed"]
        ]

    st.write(
        f"Showing {len(filtered)} stocks"
    )

    # Display stock table
    st.dataframe(
        filtered[
            [
                "Symbol",
                "Company",
                "Sector",
                "Market Cap Group",
                "Analyzed"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    # Download filtered stocks
    st.download_button(
        "⬇️ Download Filtered Stock List",

        data=filtered.to_csv(
            index=False
        ).encode("utf-8"),

        file_name="nifty500_stock_list.csv",

        mime="text/csv"
    )

    st.divider()

    # Update chart analysis completion
    st.subheader("Update Chart Completion")

    symbols = filtered["Symbol"].tolist()

    if symbols:

        selected_symbol = st.selectbox(
            "Select stock",
            symbols
        )

        current_status = (
            st.session_state.analysis_status.get(
                selected_symbol,
                False
            )
        )

        new_status = st.checkbox(
            "Chart analysis completed",
            value=current_status
        )

        if st.button("Save Analysis Status"):

            st.session_state.analysis_status[
                selected_symbol
            ] = new_status

            st.success(
                f"{selected_symbol} status updated."
            )

            st.rerun()

    else:

        st.info(
            "No stocks match your filters."
        )
