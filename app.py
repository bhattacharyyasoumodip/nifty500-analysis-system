
import streamlit as st
import pandas as pd
import requests
from io import StringIO
from supabase import create_client


# =============================================
# 1. PAGE CONFIGURATION
# =============================================

st.set_page_config(
    page_title="Nifty 500 Analysis",
    page_icon="📈",
    layout="wide"
)


# =============================================
# 2. SUPABASE CONNECTION
# =============================================

if "supabase_client" not in st.session_state:

    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        st.session_state.supabase_client = create_client(
            supabase_url,
            supabase_key
        )

    except Exception as error:

        st.error("Supabase connection configuration is missing.")

        st.info(
            "Please check SUPABASE_URL and SUPABASE_KEY "
            "in Streamlit App Settings → Secrets."
        )

        st.stop()


supabase = st.session_state.supabase_client


# =============================================
# 3. USER AUTHENTICATION
# =============================================

if "user" not in st.session_state:
    st.session_state.user = None


# LOGIN SCREEN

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

                        st.success(
                            "Login successful!"
                        )

                        st.rerun()

                    else:

                        st.error(
                            "Unable to authenticate your account."
                        )

                except Exception:

                    st.error(
                        "Login failed. Please check your "
                        "email and password."
                    )

        st.caption(
            "Private access to your personal Nifty 500 dashboard."
        )

    st.stop()


# =============================================
# 4. AUTHENTICATED USER INFORMATION
# =============================================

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

        st.session_state.pop(
            "universe", None
        )

        st.session_state.pop(
            "group_counts", None
        )

        st.session_state.analysis_status = {}
        st.session_state.priority_status = {}

        st.rerun()


# =============================================
# 5. PAGE HEADER
# =============================================

st.title("📈 Nifty 500 Analysis Terminal")

st.caption(
    "Personal Technical Analysis & Stock Tracking System"
)

st.divider()


# =============================================
# 6. OFFICIAL INDEX DATA SOURCES
# =============================================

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


# =============================================
# 7. DATA LOADER
# =============================================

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


def find_column(df, names):

    for name in names:

        for col in df.columns:

            if col.lower().strip() == name.lower():

                return col

    return None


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
            "Symbol column not found"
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


# =============================================
# 8. LOAD STOCK UNIVERSE
# =============================================

@st.cache_data(ttl=3600)
def load_universe():

    master_raw = download_index(
        URLS["Nifty 500"]
    )

    master = prepare_index(
        master_raw
    )

    groups = {}

    for index_name in [

        "Nifty 100",

        "Nifty Midcap 150",

        "Nifty Smallcap 250"

    ]:

        try:

            raw = download_index(
                URLS[index_name]
            )

            groups[index_name] = set(
                prepare_index(raw)["Symbol"]
            )

        except Exception:

            groups[index_name] = set()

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


# =============================================
# 9. SESSION STATE
# =============================================

if "analysis_status" not in st.session_state:

    st.session_state.analysis_status = {}


if "priority_status" not in st.session_state:

    st.session_state.priority_status = {}


# =============================================
# 10. SIDEBAR NAVIGATION
# =============================================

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


# =============================================
# 11. LOAD STOCK DATA
# =============================================

if "universe" not in st.session_state:

    st.info(
        "Load the official Nifty index constituents to begin."
    )

    if st.button(
        "📥 Import Official Nifty 500 Data",
        type="primary"
    ):

        with st.spinner(
            "Downloading official index data..."
        ):

            try:

                universe, groups = load_universe()

                st.session_state.universe = universe

                st.session_state.group_counts = {

                    name: len(symbols)

                    for name, symbols in groups.items()

                }

                st.rerun()

            except Exception as error:

                st.error(
                    "Automatic import failed. "
                    "Please retry later or check your connection."
                )

                st.caption(str(error))

    st.caption(
        "Source: NSE Indices official constituent CSV files."
    )


else:

    df = st.session_state.universe.copy()


    # =========================================
    # 12. OVERVIEW
    # =========================================

    if page == "Overview":

        st.subheader(
            "Market Analysis Overview"
        )

        total = len(df)

        analyzed = sum(

            st.session_state.analysis_status.get(
                s, False
            )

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

        counts = df[
            "Market Cap Group"
        ].value_counts()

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
            "Constituent counts and progress reflect "
            "the data currently loaded."
        )


    # =========================================
    # 13. STOCK UNIVERSE
    # =========================================

    elif page == "Stock Universe":

        st.subheader(
            "Nifty 500 Master Stock Universe"
        )

        st.caption(
            f"Total imported stocks: {len(df)}"
        )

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

                filtered["Market Cap Group"]
                == selected_cap

            ]

        if selected_sector != "All":

            filtered = filtered[

                filtered["Sector"]
                == selected_sector

            ]

        filtered["Analyzed"] = filtered["Symbol"].map(

            lambda s:

            st.session_state.analysis_status.get(
                s, False
            )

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

        symbols = filtered[
            "Symbol"
        ].tolist()

        if symbols:

            selected_symbol = st.selectbox(

                "Select stock",

                symbols

            )

            current_status = (
                st.session_state.analysis_status.get(
                    selected_symbol, False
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


    # =========================================
    # 14. STOCK SCANNER
    # =========================================

    elif page == "Stock Scanner":

        st.subheader(
            "Automated Stock Scanner"
        )

        st.info(

            "Technical indicators and automatic "
            "price scanning will be developed "
            "in a later phase."

        )


    # =========================================
    # 15. WATCHLISTS
    # =========================================

    elif page == "Watchlists":

        st.subheader(
            "My Watchlists"
        )

        st.info(

            "Priority-based watchlists will be connected "
            "after the analysis tracker."

        )


    # =========================================
    # 16. CHART ANALYSIS
    # =========================================

    elif page == "Chart Analysis":

        st.subheader(
            "Manual Chart Analysis"
        )

        st.info(

            "Manual support, resistance and Investing.com "
            "chart links will be added in a later phase."

        )


    # =========================================
    # 17. PRICE ALERTS
    # =========================================

    elif page == "Price Alerts":

        st.subheader(
            "Price Alerts"
        )

        st.info(

            "Price monitoring will be connected "
            "after the market-data engine."

        )


    # =========================================
    # 18. ANALYSIS HISTORY
    # =========================================

    elif page == "Analysis History":

        st.subheader(
            "Analysis History"
        )

        st.info(

            "Historical analysis storage will be connected "
            "to the cloud database."

        )


    # =========================================
    # 19. FOOTER
    # =========================================

    st.divider()

    st.caption(

        "Nifty 500 Analysis Terminal | "

        "Data source: NSE Indices | "

        "Market data and automation: Under development"

    )
