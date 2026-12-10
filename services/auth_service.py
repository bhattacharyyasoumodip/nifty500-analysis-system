import streamlit as st


def login_user(supabase, email, password):
    """
    Authenticate a user using Supabase.
    """

    if not email or not password:
        return False, "Please enter your email and password."

    try:

        response = supabase.auth.sign_in_with_password({
            "email": email.strip(),
            "password": password
        })

        if response.user:

            st.session_state.user = response.user

            st.session_state.universe = None

            return True, "Login successful."

        return False, "Login unsuccessful."

    except Exception as error:

        return False, f"Login failed: {error}"


def logout_user(supabase):
    """
    Sign out the current user.
    """

    try:
        supabase.auth.sign_out()

    finally:

        st.session_state.user = None
        st.session_state.universe = None

        st.session_state.group_counts = {}
        st.session_state.analysis_status = {}
        st.session_state.priority_status = {}

        st.session_state.flash_message = None
