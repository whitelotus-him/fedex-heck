"""
FedEx DCA Platform - Authentication & Authorization

Handles:
- User login/logout
- Role-based access control (RBAC)
- Session management
"""

import streamlit as st
from typing import Optional, Dict, Any


# Demo users (in production, this would be in a database)
DEMO_USERS = {
    "executive@fedex.com": {
        "password": "demo123",
        "role": "Executive",
        "name": "Sarah Chen",
        "dca_id": None,
    },
    "manager@fedex.com": {
        "password": "demo123",
        "role": "Manager",
        "name": "Michael Torres",
        "dca_id": None,
    },
    "dca.agent@agency.com": {
        "password": "demo123",
        "role": "DCA Agent",
        "name": "Jessica Martinez",
        "dca_id": None,  # Will be selected on login
    },
    "analyst@fedex.com": {
        "password": "demo123",
        "role": "Analyst",
        "name": "David Kim",
        "dca_id": None,
    },
    "auditor@fedex.com": {
        "password": "demo123",
        "role": "Auditor",
        "name": "Rachel Foster",
        "dca_id": None,
    },
}


def initialize_session_state():
    """Initialize authentication session state variables."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user_email" not in st.session_state:
        st.session_state.user_email = None
    if "user_role" not in st.session_state:
        st.session_state.user_role = None
    if "user_name" not in st.session_state:
        st.session_state.user_name = None
    if "user_dca_id" not in st.session_state:
        st.session_state.user_dca_id = None
    if "full_view_mode" not in st.session_state:
        st.session_state.full_view_mode = False


def authenticate(email: str, password: str, dca_id: Optional[int] = None) -> bool:
    """
    Authenticate user with email and password.
    
    Args:
        email: User email
        password: User password
        dca_id: DCA ID (required for DCA Agent role)
    
    Returns:
        True if authentication successful, False otherwise
    """
    if email in DEMO_USERS:
        user = DEMO_USERS[email]
        if user["password"] == password:
            # Store user info in session
            st.session_state.authenticated = True
            st.session_state.user_email = email
            st.session_state.user_role = user["role"]
            st.session_state.user_name = user["name"]
            st.session_state.user_dca_id = dca_id if user["role"] == "DCA Agent" else None
            return True
    return False


def logout():
    """Logout current user and clear session."""
    st.session_state.authenticated = False
    st.session_state.user_email = None
    st.session_state.user_role = None
    st.session_state.user_name = None
    st.session_state.user_dca_id = None
    st.session_state.full_view_mode = False


def is_authenticated() -> bool:
    """Check if user is authenticated."""
    return st.session_state.get("authenticated", False)


def get_current_user() -> Optional[Dict[str, Any]]:
    """Get current logged-in user info."""
    if not is_authenticated():
        return None
    
    return {
        "email": st.session_state.user_email,
        "role": st.session_state.user_role,
        "name": st.session_state.user_name,
        "dca_id": st.session_state.user_dca_id,
    }


def has_access(page: str) -> bool:
    """
    Check if current user has access to a page.
    
    Args:
        page: Page name
    
    Returns:
        True if user has access, False otherwise
    """
    # If full view mode is enabled (demo only), grant access
    if st.session_state.get("full_view_mode", False):
        return True
    
    if not is_authenticated():
        return False
    
    role = st.session_state.user_role
    
    from config.permissions import ROLE_PERMISSIONS
    
    return page in ROLE_PERMISSIONS.get(role, [])


def render_login_page():
    """Render the login page."""
    st.set_page_config(page_title="FedEx DCA Platform - Login", page_icon="📦", layout="centered")
    
    # Center content
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.image("https://via.placeholder.com/300x80/4B0082/FFFFFF?text=FedEx+Collections", use_container_width=True)
        
        st.markdown("# 🔐 Login")
        st.markdown("### FedEx DCA Collections Platform")
        
        st.markdown("---")
        
        # Login form
        with st.form("login_form"):
            email = st.text_input(
                "Email",
                placeholder="user@fedex.com",
                help="Use one of the demo accounts"
            )
            
            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter password",
                help="Password: demo123 for all demo accounts"
            )
            
            # DCA selection (only for DCA Agent)
            dca_id = None
            if email == "dca.agent@agency.com":
                from database import db_manager
                dcas = db_manager.get_all_dcas()
                if dcas:
                    dca_options = {dca["name"]: dca["dca_id"] for dca in dcas}
                    selected_dca = st.selectbox(
                        "Select Your DCA",
                        options=list(dca_options.keys()),
                        help="Which DCA do you represent?"
                    )
                    dca_id = dca_options[selected_dca]
            
            submit = st.form_submit_button("Login", use_container_width=True, type="primary")
            
            if submit:
                if not email or not password:
                    st.error("Please enter both email and password")
                elif email == "dca.agent@agency.com" and not dca_id:
                    st.error("Please select your DCA")
                elif authenticate(email, password, dca_id):
                    st.success(f"Welcome, {st.session_state.user_name}!")
                    st.rerun()
                else:
                    st.error("Invalid email or password")
        
        st.markdown("---")
        
        # Demo accounts
        with st.expander("📋 Demo Accounts"):
            st.markdown(
                """
                **Available Demo Users:**
                
                | Email | Role | Password |
                |-------|------|----------|
                | executive@fedex.com | Executive | demo123 |
                | manager@fedex.com | Manager | demo123 |
                | dca.agent@agency.com | DCA Agent | demo123 |
                | analyst@fedex.com | Analyst | demo123 |
                | auditor@fedex.com | Auditor | demo123 |
                
                **Role Capabilities:**
                - **Executive:** High-level dashboards and forecasts
                - **Manager:** Full access to all features
                - **DCA Agent:** Only cases assigned to them
                - **Analyst:** Read-only access to analytics
                - **Auditor:** Compliance and audit trail only
                """
            )
