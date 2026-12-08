import streamlit as st
import pandas as pd
import requests

from io import StringIO
from datetime import datetime, timezone
from supabase import create_client


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Nifty 500 Analysis",
    page_icon="📈",
    layout="wide"
)


# =====================================================
# 2. SUPABASE CONNECTION
# =====================================================

if "supabase_client" not in st.session_state:

    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        st.session_state.supabase_client = create_client(
            supabase_url,
            supabase_key
        )

    except Exception as error:
        st.error("Supabase configuration error.")
        st.caption(str(error))
        st.stop()


supabase = st.session_state.supabase_client


# =====================================================
# 3. SESSION STATE INITIALIZATION
# =====================================================

defaults = {
    "user": None,
    "universe": None,
    "group_counts": {},
    "analysis_status": {},
    "priority_status": {},
    "flash_message": None
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# 4. LOGIN SYSTEM
# =====================================================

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

            email = st.text_input("Email Address")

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

            if not email or not password:

                st.warning(
                    "Please enter your email and password."
                )

            else:

                try:

                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if response.user:

                        st.session_state.user = response.user

                        st.session_state.universe = None

                        st.rerun()

                    else:

                        st.error("Login unsuccessful.")

                except Exception as error:

                    st.error("Login failed.")

                    st.caption(str(error))

        st.caption(
            "Private access to your personal dashboard."
        )

    st.stop()


# =====================================================
# 5. LOGGED-IN USER
# =====================================================

st.sidebar.title("👤 My Account")

st.sidebar.success(
    f"Logged in: {st.session_state.user.email}"
)

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    try:
        supabase.auth.sign_out()

    finally:

        st.session_state.user = None
        st.session_state.universe = None

        st.session_state.group_counts = {}
        st.session_state.analysis_status = {}
        st.session_state.priority_status = {}

        st.rerun()


# =====================================================
# 6. DATABASE FUNCTIONS
# =====================================================

def load_stocks_from_supabase():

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
        return pd.DataFrame()

    df = pd.DataFrame(records)

    df = df.rename(columns={
        "symbol": "Symbol",
        "company_name": "Company",
        "sector": "Sector",
        "market_cap_group": "Market Cap Group"
    })

    return df


def save_stocks_to_supabase(df):

    db_df = df.rename(columns={
        "Symbol": "symbol",
        "Company": "company_name",
        "Sector": "sector",
        "Market Cap Group": "market_cap_group"
    })

    db_df = db_df[
        [
            "symbol",
            "company_name",
            "sector",
            "market_cap_group"
        ]
    ].copy()

    # Convert missing values into JSON-compatible nulls.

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


# =====================================================
# 7. OFFICIAL NSE DATA SOURCES
# =====================================================

URLS = {

    "Nifty 500":
        "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv",

    "Nifty 100":
        "https://www.niftyindices.com/IndexConstituent/ind_nifty100list.csv",

    "Nifty Midcap 150":
        "https://www.niftyindices.com/IndexConstituent/ind_niftymidcap150list.csv",

    "Nifty Smallcap 250":
        "https://www.niftyindices.com/IndexConstituent/ind_niftysmallcap250list.csv"

}


HEADERS = {

    "User-Agent": "Mozilla/5.0",

    "Referer": "https://www.niftyindices.com/"

}


# =====================================================
# 8. DOWNLOAD INDEX DATA
# =====================================================

@st.cache_data(ttl=3600)
def download_index(url):

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=25
    )

    response.raise_for_status()

    df = pd.read_csv(
        StringIO(
            response.content.decode("utf-8-sig")
        )
    )

    df.columns = df.columns.str.strip()

    return df


# =====================================================
# 9. IDENTIFY NSE COLUMNS
# =====================================================

def find_column(df, names):

    for name in names:

        for col in df.columns:

            if col.lower().strip() == name.lower():

                return col

    return None


# =====================================================
# 10. PREPARE STOCK DATA
# =====================================================

def prepare_index(df):

    symbol_col = find_column(
        df,
        ["Symbol"]
    )

    company_col = find_column(
        df,
        ["Company Name", "Company"]
    )

    industry_col = find_column(
        df,
        ["Industry", "Basic Industry", "Sector"]
    )

    if symbol_col is None:

        raise ValueError(
            "NSE Symbol column not found."
        )

    result = pd.DataFrame()

    result["Symbol"] = (
        df[symbol_col]
        .astype(str)
        .str.strip()
    )

    result["Company"] = (

        df[company_col].astype(str).str.strip()

        if company_col

        else result["Symbol"]

    )

    result["Sector"] = (

        df[industry_col].astype(str).str.strip()

        if industry_col

        else "Not classified"

    )

    result = result[
        result["Symbol"].notna()
        & (result["Symbol"] != "")
        & (result["Symbol"].str.lower() != "nan")
    ]

    return result.drop_duplicates("Symbol")


# =====================================================
# 11. LOAD COMPLETE NIFTY 500 UNIVERSE
# =====================================================

@st.cache_data(ttl=3600)
def load_universe():

    master_raw = download_index(
        URLS["Nifty 500"]
    )

    master = prepare_index(master_raw)

    groups = {}

    index_names = [
        "Nifty 100",
        "Nifty Midcap 150",
        "Nifty Smallcap 250"
    ]

    for index_name in index_names:

        raw = download_index(
            URLS[index_name]
        )

        groups[index_name] = set(
            prepare_index(raw)["Symbol"]
        )

    master["Market Cap Group"] = "Unclassified"

    master.loc[
        master["Symbol"].isin(
            groups["Nifty 100"]
        ),
        "Market Cap Group"
    ] = "Large Cap"

    master.loc[
        master["Symbol"].isin(
            groups["Nifty Midcap 150"]
        ),
        "Market Cap Group"
    ] = "Mid Cap"

    master.loc[
        master["Symbol"].isin(
            groups["Nifty Smallcap 250"]
        ),
        "Market Cap Group"
    ] = "Small Cap"

    return master, groups


# =====================================================
# 12. SYNCHRONIZE NSE DATA WITH SUPABASE
# =====================================================

def synchronize_stocks():

    with st.spinner(
        "Downloading official NSE stock data..."
    ):

        universe, groups = load_universe()

    with st.spinner(
        "Saving stock records to Supabase..."
    ):

        saved_count = save_stocks_to_supabase(
            universe
        )

    st.session_state.universe = universe

    st.session_state.group_counts = {
        name: len(symbols)
        for name, symbols in groups.items()
    }

    st.session_state.flash_message = (
        f"Successfully synchronized {saved_count} stocks with Supabase."
    )

    st.rerun()


# =====================================================
# 13. LOAD EXISTING STOCKS FROM DATABASE
# =====================================================

if st.session_state.universe is None:

    try:

        with st.spinner(
            "Loading your stocks from Supabase..."
        ):

            db_stocks = load_stocks_from_supabase()

            st.session_state.universe = db_stocks

    except Exception as error:

        st.error(
            "Unable to load stocks from Supabase."
        )

        st.warning(
            "Check your Row Level Security policies "
            "and authenticated user permissions."
        )

        st.code(str(error))

        st.stop()


# =====================================================
# 14. NAVIGATION
# =====================================================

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


# =====================================================
# 15. PAGE HEADER
# =====================================================

st.title("📈 Nifty 500 Analysis Terminal")

st.caption(
    "Personal Technical Analysis & Stock Tracking System"
)

st.divider()


if st.session_state.flash_message:

    st.success(
        st.session_state.flash_message
    )

    st.session_state.flash_message = None


df = st.session_state.universe.copy()


# =====================================================
# 16. EMPTY DATABASE
# =====================================================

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

            synchronize_stocks()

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


# =====================================================
# 17. OVERVIEW
# =====================================================

if page == "Overview":

    st.subheader(
        "Market Analysis Overview"
    )

    total = len(df)

    analyzed = sum(
        st.session_state.analysis_status.get(s, False)
        for s in df["Symbol"]
    )

    high_priority = sum(
        v == "High"
        for v in st.session_state.priority_status.values()
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Stock Universe",
        total
    )

    c2.metric(
        "Charts Analyzed",
        analyzed
    )

    c3.metric(
        "High Priority",
        high_priority
    )

    c4.metric(
        "Remaining",
        total - analyzed
    )

    st.divider()

    st.subheader(
        "Market Cap Distribution"
    )

    counts = (
        df["Market Cap Group"]
        .fillna("Unclassified")
        .value_counts()
    )

    st.bar_chart(counts)

    st.subheader(
        "Analysis Progress"
    )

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


# =====================================================
# 18. STOCK UNIVERSE
# =====================================================

elif page == "Stock Universe":

    st.subheader(
        "Nifty 500 Master Stock Universe"
    )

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

            synchronize_stocks()

        except Exception as error:

            st.error(
                "Synchronization failed."
            )

            st.code(str(error))

    st.divider()

    search = st.text_input(
        "🔎 Search company or NSE symbol"
    )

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

    analysis_filter = st.selectbox(
        "Chart Analysis Status",
        [
            "All",
            "Not Analyzed",
            "Analyzed"
        ]
    )

    filtered = df.copy()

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

    if selected_cap != "All":

        filtered = filtered[
            filtered["Market Cap Group"] == selected_cap
        ]

    if selected_sector != "All":

        filtered = filtered[
            filtered["Sector"] == selected_sector
        ]

    filtered["Analyzed"] = filtered["Symbol"].map(
        lambda s:
        st.session_state.analysis_status.get(s, False)
    )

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

    st.download_button(
        "⬇️ Download Filtered Stock List",
        data=filtered.to_csv(
            index=False
        ).encode("utf-8"),
        file_name="nifty500_stock_list.csv",
        mime="text/csv"
    )

    st.divider()

    st.subheader(
        "Update Chart Completion"
    )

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

        if st.button(
            "Save Analysis Status"
        ):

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


# =====================================================
# 19. STOCK SCANNER
# =====================================================

elif page == "Stock Scanner":

    st.subheader(
        "Automated Stock Scanner"
    )

    st.info(
        "Technical indicators and automatic price scanning "
        "will be developed in a later phase."
    )


# =====================================================
# 20. WATCHLISTS
# =====================================================

elif page == "Watchlists":

    st.subheader(
        "My Watchlists"
    )

    st.info(
        "Priority-based watchlists will be connected "
        "in a later development phase."
    )


# =====================================================
# 21. CHART ANALYSIS
# =====================================================

elif page == "Chart Analysis":

    st.subheader(
        "Manual Chart Analysis"
    )

    st.info(
        "Manual support, resistance and chart links "
        "will be added in a later development phase."
    )


# =====================================================
# 22. PRICE ALERTS
# =====================================================

elif page == "Price Alerts":

    st.subheader(
        "Price Alerts"
    )

    st.info(
        "Price monitoring will be connected "
        "after the market-data engine."
    )


# =====================================================
# 23. ANALYSIS HISTORY
# =====================================================

elif page == "Analysis History":

    st.subheader(
        "Analysis History"
    )

    st.info(
        "Historical analysis storage will be "
        "connected in a later development phase."
    )


# =====================================================
# 24. FOOTER
# =====================================================

st.divider()

st.caption(
    "Nifty 500 Analysis Terminal | "
    "Official data source: NSE Indices | "
    "Database: Supabase"
)
