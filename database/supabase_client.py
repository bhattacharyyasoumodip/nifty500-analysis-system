
import streamlit as st
from supabase import create_client


@st.cache_resource
def get_supabase_client():
    """
    Create and reuse the Supabase connection.
    """

    try:
        supabase_url = st.secrets["SUPABASE_URL"]
        supabase_key = st.secrets["SUPABASE_KEY"]

        client = create_client(
            supabase_url,
            supabase_key
        )

        return client

    except Exception as error:
        st.error("Supabase configuration error.")
        st.caption(str(error))
        st.stop()
