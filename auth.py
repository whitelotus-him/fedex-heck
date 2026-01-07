"""
FedEx DCA Platform - Authentication Module
Handles user login, session management, and role-based access control
"""

import streamlit as st
import hashlib


# Demo user credentials (in production, use a database)
DEMO_USERS = {
    "analyst@fedex.com": {
        "password": hashlib.sha256("analyst123".encode()).hexdigest(),
        "role": "Analyst",
        "name": "John Analyst"
    },
    "dca@agency.com": {
        "password": hashlib.sha256("dca123".encode()).hexdigest(),
        "role": "DCA",
        "name": "Sarah DCA"
    },
    "admin@fedex.com": {
        "password": hashlib.sha256("admin123".encode()).hexdigest(),
        "role": "Admin",
        "name": "Admin User"
    }
}


def initialize_session_state():
    """Initialize session state variables."""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user_role' not in st.session_state:
        st.session_state.user_role = None
    if 'user_email' not in st.session_state:
        st.session_state.user_email = None
    if 'user_name' not in st.session_state:
        st.session_state.user_name = None


def verify_credentials(email: str, password: str) -> dict:
    """Verify user credentials and return user info if valid."""
    if email in DEMO_USERS:
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        if hashed_password == DEMO_USERS[email]["password"]:
            return {
                "email": email,
                "role": DEMO_USERS[email]["role"],
                "name": DEMO_USERS[email]["name"]
            }
    return None


def login_user(user_info: dict):
    """Set session state for logged-in user."""
    st.session_state.authenticated = True
    st.session_state.user_email = user_info["email"]
    st.session_state.user_role = user_info["role"]
    st.session_state.user_name = user_info["name"]


def logout_user():
    """Clear session state and log out user."""
    st.session_state.authenticated = False
    st.session_state.user_role = None
    st.session_state.user_email = None
    st.session_state.user_name = None


def show_login():
    """Display the login page."""
    st.markdown("## 🔐 Login")
    st.markdown("### FedEx DCA Collections Platform")
    st.markdown("---")
    
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="user@fedex.com")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submit = st.form_submit_button("Login", use_container_width=True)
        
        if submit:
            if not email or not password:
                st.error("⚠️ Please enter both email and password")
            else:
                user_info = verify_credentials(email, password)
                if user_info:
                    login_user(user_info)
                    st.success(f"✅ Welcome, {user_info['name']}!")
                    st.rerun()
                else:
                    st.error("❌ Invalid email or password")
    
    st.markdown("---")
    
    # Show demo accounts
        # Show demo accounts
    with st.expander("📋 Demo Accounts"):
        st.markdown("""
        **Admin Account (Full Access):**
        - Email: `admin@fedex.com`
        - Password: `admin123`

        **Analyst Account:**(role based access to features)
        - Email: `analyst@fedex.com`
        - Password: `analyst123`
        
        **DCA Account:**
        - Email: `dca@agency.com`
        - Password: `dca123`
        
        """)



def require_authentication():
    """Check if user is authenticated, show login if not."""
    initialize_session_state()
    
    if not st.session_state.authenticated:
        show_login()
        st.stop()
