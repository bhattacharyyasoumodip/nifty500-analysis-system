import streamlit as st


def render(df):
    """
    Display the market analysis overview dashboard.
    """

    st.subheader("Market Analysis Overview")

    total = len(df)

    analyzed = sum(
        st.session_state.analysis_status.get(symbol, False)
        for symbol in df["Symbol"]
    )

    high_priority = sum(
        value == "High"
        for value in st.session_state.priority_status.values()
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Stock Universe", total)

    c2.metric("Charts Analyzed", analyzed)

    c3.metric("High Priority", high_priority)

    c4.metric("Remaining", total - analyzed)

    st.divider()

    st.subheader("Market Cap Distribution")

    counts = (
        df["Market Cap Group"]
        .fillna("Unclassified")
        .value_counts()
    )

    st.bar_chart(counts)

    st.subheader("Analysis Progress")

    if total:

        progress = analyzed / total

        st.progress(progress)

        st.write(
            f"{analyzed} of {total} stocks analyzed "
            f"({progress:.1%})"
        )

    st.caption(
        "Stock universe data is loaded from Supabase."
    )
