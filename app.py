
import streamlit as st

# ============================================
# 1. PAGE CONFIGURATION
# ============================================

st.set_page_config(
    page_title="Nifty 500 Analysis",
    page_icon="📈",
    layout="wide"
)


# ============================================
# 2. IMPORT APPLICATION MODULES
# ============================================

from database.supabase_client import get_supabase_client
from database.stocks_db import load_stocks_from_supabase

from services.session_service import (
    initialize_session,
    clear_user_session
)

from services.auth_service import (
    login_user,
    logout_user
)

from services.universe_service import synchronize_stocks

from views import (
    overview,
    stock_universe,
    stock_scanner,
    watchlists,
    chart_analysis,
    price_alerts,
    analysis_history
)


# ============================================
# 3. INITIALIZE SESSION
# ============================================

initialize_session()


# ============================================
# 4. SUPABASE CONNECTION
# ============================================

supabase = get_supabase_client()


# ============================================
# 5. LOGIN SCREEN
# ============================================

if st.session_state.user is None:

    st.title("📈 Nifty 500 Analysis Terminal")

    st.caption(
        "Personal Technical Analysis & Stock Tracking System"
    )

    st.divider()

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:

        st.subheader("🔐 Login to Your Account")

        with st.form("login_form"):

            email = st.text_input(
                "Email Address"
            )

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True
            )

        if login_button:

            success, message = login_user(
                supabase,
                email,
                password
            )

            if success:

                st.success(message)

                st.rerun()

            else:

                st.error(message)

        st.caption(
            "Private access to your personal dashboard."
        )

    st.stop()


# ============================================
# 6. LOGGED-IN USER
# ============================================

st.sidebar.title("👤 My Account")

st.sidebar.success(
    f"Logged in: {st.session_state.user.email}"
)

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    logout_user(supabase)

    clear_user_session()

    st.rerun()


# ============================================
# 7. LOAD STOCK UNIVERSE
# ============================================

if st.session_state.universe is None:

    try:

        with st.spinner(
            "Loading your stocks from Supabase..."
        ):

            db_stocks = load_stocks_from_supabase(
                supabase
            )

            st.session_state.universe = db_stocks

    except Exception as error:

        st.error(
            "Unable to load stocks from Supabase."
        )

        st.warning(
            "Check your Supabase permissions "
            "and Row Level Security policies."
        )

        st.code(str(error))

        st.stop()


# ============================================
# 8. NAVIGATION
# ============================================

st.sidebar.divider()

st.sidebar.title("📊 Navigation")

page = st.sidebar.radio(
    "Select Module",
    [
        "Overview",
        "Stock Universe",
        "Stock Scanner",
        "Watchlists",
        "Chart Analysis",
        "Price Alerts",
        "Analysis History"
    ]
)


# ============================================
# 9. PAGE HEADER
# ============================================

st.title("📈 Nifty 500 Analysis Terminal")

st.caption(
    "Personal Technical Analysis & Stock Tracking System"
)

st.divider()


# ============================================
# 10. FLASH MESSAGE
# ============================================

if st.session_state.flash_message:

    st.success(
        st.session_state.flash_message
    )

    st.session_state.flash_message = None


# ============================================
# 11. GET STOCK DATA
# ============================================

df = st.session_state.universe.copy()


# ============================================
# 12. EMPTY DATABASE
# ============================================

if df.empty:

    st.info(
        "Your Supabase stocks table is currently empty."
    )

    st.write(
        "Import the official NSE Nifty 500 stock universe "
        "to initialize your database."
    )

    if st.button(
        "📥 Import Nifty 500 and Save to Supabase",
        type="primary"
    ):

        try:

            synchronize_stocks(supabase)

            st.rerun()

        except Exception as error:

            st.error(
                "Stock import or database synchronization failed."
            )

            st.code(str(error))

    st.caption(
        "Your stock records will be stored permanently "
        "in your existing Supabase database."
    )

    st.stop()


# ============================================
# 13. PAGE ROUTING
# ============================================

if page == "Overview":

    overview.render(df)


elif page == "Stock Universe":

    stock_universe.render(
        df,
        supabase
    )


elif page == "Stock Scanner":

    stock_scanner.render(df)


elif page == "Watchlists":

    watchlists.render(df)


elif page == "Chart Analysis":

    chart_analysis.render(df)


elif page == "Price Alerts":

    price_alerts.render(df)


elif page == "Analysis History":

    analysis_history.render(df)


# ============================================
# 14. FOOTER
# ============================================

st.divider()

st.caption(
    "Nifty 500 Analysis Terminal | "
    "Data source: NSE Indices | "
    "Database: Supabase"
)
