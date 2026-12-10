
import streamlit as st
from supabase import create_client


def get_supabase_client():
    """
    Create and reuse a Supabase client
    separately for each Streamlit session.
    """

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

    return st.session_state.supabase_client
