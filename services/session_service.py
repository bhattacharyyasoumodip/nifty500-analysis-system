import streamlit as st


def initialize_session():
    """
    Initialize default application session variables.
    """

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


def clear_user_session():
    """
    Clear user-specific session data during logout.
    """

    st.session_state.user = None
    st.session_state.universe = None

    st.session_state.group_counts = {}
    st.session_state.analysis_status = {}
    st.session_state.priority_status = {}

    st.session_state.flash_message = None
