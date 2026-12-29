import streamlit as st
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

st.set_page_config(
    page_title="ATS Resume Scorer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

for key, default in [
    ("access_token", None),
    ("refresh_token", None),
    ("user_id", None),
    ("user_email", None),
    ("auth_error", None),
    ("auth_info", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state.access_token and "code" in st.query_params:
    from frontend.services import supabase_client

    result = supabase_client.exchange_code_for_session(
        st.query_params["code"], st.query_params.get("oauth_flow")
    )

    st.query_params.clear()
    st.session_state.pop("google_oauth", None)
    if "error" in result:
        st.session_state.auth_error = f"Google sign-in failed: {result['error']}"
    else:
        st.session_state.access_token = result["access_token"]
        st.session_state.refresh_token = result["refresh_token"]
        st.session_state.user_id = result["user_id"]
        st.session_state.user_email = result["email"]
        st.rerun()


def load_css():
    try:
        css_path = Path(__file__).parent / "assets" / "styles.css"
        with open(css_path, "r") as f:
            return f"<style>{f.read()}</style>"
    except FileNotFoundError:
        return ""


st.markdown(load_css(), unsafe_allow_html=True)


@st.cache_data(ttl=30, show_spinner=False)
def backend_is_reachable() -> bool:
    from frontend.services import api_client

    try:
        api_client.health_check()
        return True
    except Exception:
        return False


if not backend_is_reachable():
    st.warning(
        "Backend API is not deployed or is currently unreachable. Resume analysis, "
        "history, and PDF export will not work until the FastAPI backend is running."
    )

if "current_view" not in st.session_state:
    st.session_state.current_view = "landing"

with st.sidebar:
    st.markdown("## Navigation")

    if st.button("🏠 Home", use_container_width=True):
        st.session_state.current_view = "landing"
        st.rerun()

    if st.button("🎯 ATS Scorer", use_container_width=True):
        st.session_state.current_view = "scorer"
        st.rerun()

    if st.button("📊 History", use_container_width=True):
        st.session_state.current_view = "history"
        st.rerun()

    if st.button("📚 Resources", use_container_width=True):
        st.session_state.current_view = "resources"
        st.rerun()

    st.markdown("---")
    st.markdown("### 👤 Account")

    from frontend.services import supabase_client

    if st.session_state.access_token:
        st.caption(f"Signed in as **{st.session_state.user_email}**")
        if st.button("Sign Out", use_container_width=True):
            supabase_client.sign_out()
            for k in ("access_token", "refresh_token", "user_id", "user_email"):
                st.session_state[k] = None
            st.rerun()
    else:
        if st.session_state.auth_error:
            st.error(st.session_state.auth_error)
            st.session_state.auth_error = None
        if st.session_state.auth_info:
            st.info(st.session_state.auth_info)
            st.session_state.auth_info = None

        tab_in, tab_up = st.tabs(["Sign In", "Sign Up"])

        with tab_in:
            email = st.text_input(
                "Email", placeholder="Enter your email", key="signin_email"
            )
            password = st.text_input(
                "Password", placeholder="Enter your password", type="password", key="signin_pw"
            )
            if st.button("Sign In", use_container_width=True, key="signin_submit"):
                result = supabase_client.sign_in_with_password(email, password)
                if "error" in result:
                    st.session_state.auth_error = result["error"]
                else:
                    st.session_state.access_token = result["access_token"]
                    st.session_state.refresh_token = result["refresh_token"]
                    st.session_state.user_id = result["user_id"]
                    st.session_state.user_email = result["email"]
                st.rerun()

        with tab_up:
            email_up = st.text_input(
                "Email", placeholder="Enter your email", key="signup_email"
            )
            password_up = st.text_input(
                "Password (min 6 chars)",
                placeholder="Create a password",
                type="password",
                key="signup_pw",
            )
            if st.button(
                "Create account", use_container_width=True, key="signup_submit"
            ):
                result = supabase_client.sign_up_with_password(email_up, password_up)
                if "error" in result:
                    st.session_state.auth_error = result["error"]
                elif result.get("pending_confirmation"):
                    st.session_state.auth_info = f"Check your inbox — confirmation email sent to {result['email']}."
                else:
                    st.session_state.access_token = result["access_token"]
                    st.session_state.refresh_token = result["refresh_token"]
                    st.session_state.user_id = result["user_id"]
                    st.session_state.user_email = result["email"]
                st.rerun()

        st.markdown(
            "<div style='text-align:center; margin: 8px 0; color:#94a3b8;'>or</div>",
            unsafe_allow_html=True,
        )

        if "google_oauth" not in st.session_state:
            st.session_state.google_oauth = supabase_client.google_oauth_url()
        oauth = st.session_state.google_oauth
        if "error" in oauth:
            st.caption(f"Google sign-in unavailable: {oauth['error']}")
        else:
            oauth_url = escape(oauth["url"], quote=True)
            st.markdown(
                f'<a href="{oauth_url}" target="_self" rel="noopener" '
                'style="display:block;text-align:center;text-decoration:none;'
                'padding:0.55rem 1rem;border:1px solid #d1d5db;border-radius:0.5rem;'
                'color:inherit;background:transparent;">Continue with Google</a>',
                unsafe_allow_html=True,
            )

if st.session_state.current_view == "landing":
    from frontend.views import landing

    landing.render()

elif st.session_state.current_view == "scorer":
    from frontend.views import scorer

    scorer.render()

elif st.session_state.current_view == "history":
    from frontend.views import history

    history.render()

elif st.session_state.current_view == "resources":
    from frontend.views import resources

    resources.render()
