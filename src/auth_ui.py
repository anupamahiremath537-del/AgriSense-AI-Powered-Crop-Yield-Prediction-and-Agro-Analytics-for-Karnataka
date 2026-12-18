"""
AgriLogin Web UI Component for AgriSense Karnataka
Features:
- Fullscreen looping 3D agricultural motion background video
- Crisp white cards with solid 2px black borders and drop shadow
- Top medallion replaced with vibrant organic green agricultural leaves illustration (no black circle)
- Sign In ("Welcome Back"): Email Address (with mail icon), Password (with lock icon),
  Remember me + Forgot Password row, full-width navy pill Sign In button
- "New to the platform?" displayed dark, prominent, and centered, with a real black-bordered
  "Sign Up" pill button directly below it
- Sign Up ("Create Account"): Full Name, Email Address, Create Password, Confirm Password,
  Terms & Conditions checkbox, full-width navy pill Register button
- "Already have an account?" displayed dark, prominent, and centered, with a real black-bordered
  "Sign In" pill button directly below it
- Forgot Password ("Reset Password"):
  1. Enter Email Address -> Send OTP
  2. Enter 6-digit OTP sent from AgriSense (devduttpadikkal1817@gmail.com) -> Verify OTP
  3. Set New Password & Confirm Password -> Reset Password
- Backend authentication against Supabase Built-in Auth (`auth.users`)
"""

from pathlib import Path
import streamlit as st
from .user_db import (
    register_user,
    verify_user,
    send_password_reset,
    verify_recovery_otp,
    complete_password_reset,
    reset_password_with_token_hash,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


# Vibrant Organic Leaves Illustration (Replaces the top round black circle)
LEAVES_IMAGE_SVG = """
<div style="display: flex; justify-content: center; margin-bottom: 10px;">
    <svg width="84" height="84" viewBox="0 0 84 84" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
            <linearGradient id="leafGradPrimary" x1="22" y1="68" x2="65" y2="16" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#15803D" />
                <stop offset="45%" stop-color="#22C55E" />
                <stop offset="100%" stop-color="#4ADE80" />
            </linearGradient>
            <linearGradient id="leafGradSecondary" x1="65" y1="68" x2="22" y2="24" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#166534" />
                <stop offset="50%" stop-color="#16A34A" />
                <stop offset="100%" stop-color="#86EFAC" />
            </linearGradient>
            <filter id="leafGlow" x="-15%" y="-15%" width="130%" height="130%">
                <feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#15803D" flood-opacity="0.32"/>
            </filter>
        </defs>
        <!-- Center Stem -->
        <path d="M42 72C42 54 42 36 42 20" stroke="#15803D" stroke-width="3.5" stroke-linecap="round"/>
        <!-- Right Main Leaf -->
        <path d="M42 42C58 40 70 28 67 15C53 17 42 28 42 42Z" fill="url(#leafGradPrimary)" filter="url(#leafGlow)"/>
        <path d="M42 42C51 35 60 26 67 15" stroke="#DCFCE7" stroke-width="1.6" stroke-linecap="round" opacity="0.85"/>
        <!-- Left Main Leaf -->
        <path d="M42 52C26 50 14 38 17 25C31 27 42 38 42 52Z" fill="url(#leafGradSecondary)" filter="url(#leafGlow)"/>
        <path d="M42 52C33 45 24 36 17 25" stroke="#DCFCE7" stroke-width="1.6" stroke-linecap="round" opacity="0.85"/>
        <!-- Top Budding Shoot -->
        <path d="M42 26C47 14 42 10 42 10C42 10 37 14 42 26Z" fill="#22C55E"/>
        <!-- Dew drop shimmers -->
        <circle cx="58" cy="24" r="2.0" fill="#FFFFFF" opacity="0.9"/>
        <circle cx="26" cy="34" r="1.8" fill="#FFFFFF" opacity="0.9"/>
        <circle cx="42" cy="18" r="1.3" fill="#FFFFFF" opacity="0.95"/>
    </svg>
</div>
"""

# Corner Botanical Watermarks
CORNER_WHEAT_SIGNIN = """
<!-- Top-right delicate beige wheat sketch -->
<svg style="position: absolute; top: 12px; right: 12px; opacity: 0.45; pointer-events: none; z-index: 1;" width="75" height="75" viewBox="0 0 75 75" fill="none">
    <path d="M15 65C32 50 50 35 65 12" stroke="#CBBFA8" stroke-width="1.8" stroke-linecap="round"/>
    <ellipse cx="52" cy="22" rx="3.2" ry="6" transform="rotate(35 52 22)" fill="#DCD3C1"/>
    <ellipse cx="60" cy="15" rx="3.2" ry="6" transform="rotate(35 60 15)" fill="#DCD3C1"/>
    <ellipse cx="43" cy="31" rx="3.2" ry="6" transform="rotate(35 43 31)" fill="#DCD3C1"/>
    <ellipse cx="34" cy="40" rx="3.0" ry="5.5" transform="rotate(35 34 40)" fill="#DCD3C1"/>
</svg>
<!-- Bottom-left dark navy wheat stalks -->
<svg style="position: absolute; bottom: 8px; left: 8px; opacity: 0.85; pointer-events: none; z-index: 1;" width="85" height="85" viewBox="0 0 85 85" fill="none">
    <path d="M8 80C16 54 26 34 38 12" stroke="#0D1B2A" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M4 80C20 62 34 44 48 22" stroke="#0D1B2A" stroke-width="1.8" stroke-linecap="round"/>
    <ellipse cx="30" cy="24" rx="4" ry="7.5" transform="rotate(-30 30 24)" fill="#0D1B2A"/>
    <ellipse cx="38" cy="16" rx="4" ry="7.5" transform="rotate(25 38 16)" fill="#0D1B2A"/>
    <ellipse cx="24" cy="38" rx="4" ry="7.5" transform="rotate(-30 24 38)" fill="#0D1B2A"/>
    <ellipse cx="32" cy="30" rx="4" ry="7.5" transform="rotate(25 32 30)" fill="#0D1B2A"/>
    <ellipse cx="42" cy="32" rx="3.5" ry="7" transform="rotate(30 42 32)" fill="#0D1B2A"/>
</svg>
"""

CORNER_WHEAT_SIGNUP = """
<!-- Top-left delicate beige wheat sketch -->
<svg style="position: absolute; top: 12px; left: 12px; opacity: 0.45; pointer-events: none; z-index: 1;" width="75" height="75" viewBox="0 0 75 75" fill="none">
    <path d="M60 65C43 50 25 35 10 12" stroke="#CBBFA8" stroke-width="1.8" stroke-linecap="round"/>
    <ellipse cx="23" cy="22" rx="3.2" ry="6" transform="rotate(-35 23 22)" fill="#DCD3C1"/>
    <ellipse cx="15" cy="15" rx="3.2" ry="6" transform="rotate(-35 15 15)" fill="#DCD3C1"/>
    <ellipse cx="32" cy="31" rx="3.2" ry="6" transform="rotate(-35 32 31)" fill="#DCD3C1"/>
    <ellipse cx="41" cy="40" rx="3.0" ry="5.5" transform="rotate(-35 41 40)" fill="#DCD3C1"/>
</svg>
<!-- Bottom-right dark navy botanical leaves -->
<svg style="position: absolute; bottom: 8px; right: 8px; opacity: 0.85; pointer-events: none; z-index: 1;" width="85" height="85" viewBox="0 0 85 85" fill="none">
    <path d="M77 80C69 54 59 34 47 12" stroke="#0D1B2A" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M81 80C65 62 51 44 37 22" stroke="#0D1B2A" stroke-width="1.8" stroke-linecap="round"/>
    <ellipse cx="55" cy="24" rx="4" ry="7.5" transform="rotate(30 55 24)" fill="#0D1B2A"/>
    <ellipse cx="47" cy="16" rx="4" ry="7.5" transform="rotate(-25 47 16)" fill="#0D1B2A"/>
    <ellipse cx="61" cy="38" rx="4" ry="7.5" transform="rotate(30 61 38)" fill="#0D1B2A"/>
    <ellipse cx="53" cy="30" rx="4" ry="7.5" transform="rotate(-25 53 30)" fill="#0D1B2A"/>
    <ellipse cx="43" cy="32" rx="3.5" ry="7" transform="rotate(-30 43 32)" fill="#0D1B2A"/>
</svg>
"""


def render_auth_page() -> bool:
    """
    Renders the continuous animated login, signup, and forgot-password portal.
    Returns True if user is authenticated, False otherwise.
    """
    if st.session_state.get("authenticated", False):
        return True

    # Check for query param navigation or Supabase recovery link (?token_hash=...&type=recovery)
    if "type" in st.query_params and st.query_params.get("type") == "recovery" and "token_hash" in st.query_params:
        st.session_state.auth_mode = "forgot"
        st.session_state.recovery_token_hash = st.query_params.get("token_hash")
        st.session_state.recovery_step = "set_password"
    elif "mode" in st.query_params:
        qp_mode = st.query_params.get("mode")
        if qp_mode in ["signin", "signup", "forgot"]:
            st.session_state.auth_mode = qp_mode

    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "signin"

    # Fullscreen Video Background + Card Styling with BLACK BORDER
    st.html("""
<video autoplay loop muted playsinline id="agri-bg-video">
    <source src="app/static/agri_login.mp4" type="video/mp4">
</video>
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* Fullscreen Background Video */
#agri-bg-video {
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    min-width: 100%;
    min-height: 100%;
    object-fit: cover;
    z-index: 0;
    pointer-events: none;
    filter: brightness(0.98);
}

/* Force transparent containers so video is visible */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background: transparent !important;
    background-color: transparent !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

header, footer, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}

/* Perfect Vertical & Horizontal Middle Centering */
.stApp {
    min-height: 100dvh !important;
    height: auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    overflow-x: hidden !important;
}

[data-testid="stAppViewContainer"] {
    min-height: 100dvh !important;
    height: auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
}

[data-testid="stAppViewContainer"] > .main,
section.main {
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    align-items: center !important;
    min-height: 100dvh !important;
    width: 100% !important;
}

.block-container {
    max-width: 440px !important;
    width: 100% !important;
    margin-top: auto !important;
    margin-bottom: auto !important;
    padding-top: 1.5rem !important;
    padding-bottom: 1.5rem !important;
    padding-left: 16px !important;
    padding-right: 16px !important;
    position: relative;
    z-index: 10;
}

/* Exact Card Container with BLACK BORDER and CRISP WHITE BACKGROUND */
.st-key-agri_auth_card,
div.st-key-agri_auth_card,
div[data-testid="stVerticalBlockBorderWrapper"],
.block-container div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF !important;
    background: #FFFFFF !important;
    border: 2px solid #000000 !important;
    border-radius: 28px !important;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.22) !important;
    padding: 36px 34px 32px 34px !important;
    position: relative !important;
    overflow: hidden !important;
}

/* Typography */
.card-title {
    text-align: center;
    font-size: 27px;
    font-weight: 800;
    color: #0D1B2A;
    letter-spacing: -0.4px;
    margin-top: 2px;
    margin-bottom: 3px;
}
.card-subtitle {
    text-align: center;
    font-size: 13.5px;
    color: #64748B;
    margin-bottom: 20px;
    font-weight: 500;
}

/* Pill Input Fields */
.stTextInput input {
    background-color: #FFFFFF !important;
    color: #0D1B2A !important;
    border: 1.5px solid #CBD5E1 !important;
    border-radius: 24px !important;
    padding: 12px 20px !important;
    font-size: 14px !important;
    box-shadow: inset 0 1px 2px rgba(0,0,0,0.02) !important;
    transition: all 0.2s ease !important;
}
.stTextInput input:focus {
    border: 2px solid #000000 !important;
    box-shadow: 0 0 0 3px rgba(0, 0, 0, 0.08) !important;
}

/* Hide "Press Enter to apply" hint text completely while preserving Enter key functionality */
[data-testid="InputInstructions"],
div[data-testid="InputInstructions"],
span[data-testid="InputInstructions"],
.stTextInput [data-testid="InputInstructions"],
.stTextInput div:has(> [data-testid="InputInstructions"]),
.stTextInput small {
    display: none !important;
    visibility: hidden !important;
    opacity: 0 !important;
    height: 0 !important;
    max-height: 0 !important;
    min-height: 0 !important;
    width: 0 !important;
    overflow: hidden !important;
    padding: 0 !important;
    margin: 0 !important;
    border: none !important;
    pointer-events: none !important;
}

/* Mail icon inside Email Address input */
input[placeholder*="Email"] {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2364748B' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='20' height='16' x='2' y='4' rx='2'/%3E%3Cpath d='m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7'/%3E%3C/svg%3E") !important;
    background-repeat: no-repeat !important;
    background-position: right 18px center !important;
    background-size: 18px 18px !important;
    padding-right: 48px !important;
}

/* Lock icon inside Password inputs */
input[type="password"] {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%2364748B' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='18' height='11' x='3' y='11' rx='2' ry='2'/%3E%3Cpath d='M7 11V7a5 5 0 0 1 10 0v4'/%3E%3C/svg%3E") !important;
    background-repeat: no-repeat !important;
    background-position: right 46px center !important;
    background-size: 17px 17px !important;
    padding-right: 48px !important;
}

/* Primary Main Button ("Sign In" / "Register" / "Reset Password") */
div.stButton > button[kind="primary"] {
    background-color: #0D1B2A !important;
    color: #FFFFFF !important;
    border: 2px solid #000000 !important;
    border-radius: 24px !important;
    padding: 13px 20px !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    box-shadow: 0 8px 24px rgba(13, 27, 42, 0.35) !important;
    transition: all 0.2s ease !important;
    width: 100% !important;
    margin-top: 6px !important;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #1B263B !important;
    border-color: #000000 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 12px 28px rgba(13, 27, 42, 0.45) !important;
}

/* Secondary Button ("Sign Up" / "Sign In" Switch Buttons) - Real Button with BLACK BORDER */
div.stButton > button[kind="secondary"] {
    background-color: #FFFFFF !important;
    color: #000000 !important;
    border: 2px solid #000000 !important;
    border-radius: 24px !important;
    padding: 12px 20px !important;
    font-size: 14.5px !important;
    font-weight: 700 !important;
    width: 100% !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08) !important;
    transition: all 0.2s ease !important;
    margin-top: 2px !important;
}
div.stButton > button[kind="secondary"]:hover {
    background-color: #000000 !important;
    color: #FFFFFF !important;
    border-color: #000000 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.2) !important;
}

/* Tertiary Link Button for Forgot Password & Resend OTP */
div.stButton > button[kind="tertiary"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: #0D1B2A !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    padding: 2px 4px !important;
    margin: 0 !important;
    min-height: auto !important;
    line-height: 1.5 !important;
    cursor: pointer !important;
}
div.stButton > button[kind="tertiary"]:hover {
    color: #1E3A8A !important;
    text-decoration: underline !important;
    background: transparent !important;
}

/* Checkbox styling */
.stCheckbox {
    margin-top: 2px !important;
    margin-bottom: 2px !important;
}
.stCheckbox label {
    font-size: 13px !important;
    color: #0D1B2A !important;
    font-weight: 500 !important;
}

/* Prominent Dark Footer Prompt Text */
.footer-prompt-text {
    text-align: center;
    color: #000000 !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    margin-top: 22px !important;
    margin-bottom: 8px !important;
    letter-spacing: -0.2px;
}

/* Spacing between inputs */
div[data-testid="stVerticalBlock"] {
    gap: 10px !important;
}

/* Right-align forgot password button container */
.forgot-align div.stButton {
    text-align: right !important;
    display: flex;
    justify-content: flex-end;
}

@media (max-width: 640px) {
    .block-container {
        padding: 0.75rem 12px !important;
    }
    .st-key-agri_auth_card,
    div.st-key-agri_auth_card,
    div[data-testid="stVerticalBlockBorderWrapper"],
    .block-container div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 24px 18px 22px 18px !important;
        border-radius: 22px !important;
    }
    .card-title {
        font-size: 22px !important;
    }
    .card-subtitle {
        font-size: 12.5px !important;
        margin-bottom: 14px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.forgot-align) {
        flex-direction: row !important;
        align-items: center !important;
        gap: 6px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.forgot-align) > div[data-testid="stColumn"] {
        flex: 1 1 50% !important;
        min-width: 0 !important;
        width: auto !important;
    }
}
</style>
""")

    mode = st.session_state.auth_mode

    with st.container(border=True, key="agri_auth_card"):

        # -------------------------------------------------------------------
        # 1. SIGN IN ("Welcome Back")
        # -------------------------------------------------------------------
        if mode == "signin":
            st.html(CORNER_WHEAT_SIGNIN)
            st.html(LEAVES_IMAGE_SVG)
            st.markdown('<div class="card-title">Welcome Back</div>', unsafe_allow_html=True)
            st.markdown('<div class="card-subtitle">Access your agricultural dashboard</div>', unsafe_allow_html=True)

            email = st.text_input("Email Address", placeholder="Email Address", label_visibility="collapsed", key="signin_email")
            password = st.text_input("Password", type="password", placeholder="Password", label_visibility="collapsed", key="signin_pass")

            # "Remember me" (left) and "Forgot Password?" (right) on the EXACT SAME ROW
            col_rem, col_fg = st.columns([1, 1], vertical_alignment="center")
            with col_rem:
                remember = st.checkbox("Remember me", value=True, key="rem_me")
            with col_fg:
                st.markdown('<div class="forgot-align">', unsafe_allow_html=True)
                if st.button("Forgot Password?", key="btn_forgot_pwd", type="tertiary"):
                    st.session_state.auth_mode = "forgot"
                    st.session_state.recovery_step = "request"
                    st.session_state.pop("recovery_ctx", None)
                    st.session_state.pop("recovery_info_msg", None)
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

            # Full-width Dark Navy Pill "Sign In" Button
            if st.button("Sign In", key="btn_signin_submit", type="primary", use_container_width=True):
                if not email or not password:
                    st.error("⚠️ Please enter both your Email Address and Password.")
                else:
                    ok, res = verify_user(email, password)
                    if ok:
                        st.session_state.authenticated = True
                        st.session_state.current_user = res
                        st.toast(f"✅ Welcome back, {res['username']}!", icon="🌾")
                        st.rerun()
                    else:
                        st.error(f"❌ {res}")

            # Dark, prominent prompt text
            st.markdown('<div class="footer-prompt-text">New to the platform?</div>', unsafe_allow_html=True)

            # Real "Sign Up" button with black border directly below the prompt
            if st.button("Sign Up", key="btn_goto_signup", type="secondary", use_container_width=True):
                st.session_state.auth_mode = "signup"
                st.rerun()

        # -------------------------------------------------------------------
        # 2. SIGN UP ("Create Account")
        # -------------------------------------------------------------------
        elif mode == "signup":
            st.html(CORNER_WHEAT_SIGNUP)
            st.html(LEAVES_IMAGE_SVG)
            st.markdown('<div class="card-title">Create Account</div>', unsafe_allow_html=True)
            st.markdown('<div class="card-subtitle">Join our farming & agriculture network</div>', unsafe_allow_html=True)

            full_name = st.text_input("Full Name", placeholder="Full Name", label_visibility="collapsed", key="signup_name")
            email = st.text_input("Email Address", placeholder="Email Address", label_visibility="collapsed", key="signup_email")
            create_pwd = st.text_input("Create Password", type="password", placeholder="Create Password", label_visibility="collapsed", key="signup_pwd")
            confirm_pwd = st.text_input("Confirm Password", type="password", placeholder="Confirm Password", label_visibility="collapsed", key="signup_confirm")

            agree = st.checkbox("I agree to the Terms & Conditions", value=True, key="terms_agree")

            # Full-width Dark Navy Pill "Register" Button
            if st.button("Register", key="btn_register_submit", type="primary", use_container_width=True):
                if not agree:
                    st.error("⚠️ Please accept the Terms & Conditions to register.")
                else:
                    ok, msg = register_user(full_name, email, create_pwd, confirm_pwd)
                    if ok:
                        st.success(f"✅ {msg}")
                        st.session_state.auth_mode = "signin"
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

            # Dark, prominent prompt text
            st.markdown('<div class="footer-prompt-text">Already have an account?</div>', unsafe_allow_html=True)

            # Real "Sign In" button with black border directly below the prompt
            if st.button("Sign In", key="btn_goto_signin", type="secondary", use_container_width=True):
                st.session_state.auth_mode = "signin"
                st.rerun()

        # -------------------------------------------------------------------
        # 3. FORGOT PASSWORD ("Reset Password" via Email OTP, No CAPTCHA)
        # -------------------------------------------------------------------
        elif mode == "forgot":
            st.html(LEAVES_IMAGE_SVG)
            st.markdown('<div class="card-title">Reset Password</div>', unsafe_allow_html=True)

            rec_step = st.session_state.get("recovery_step", "request")
            rec_token_hash = st.session_state.get("recovery_token_hash", "")
            rec_email = st.session_state.get("recovery_email", "")

            if st.session_state.get("recovery_info_msg"):
                st.success(f"✅ {st.session_state.recovery_info_msg}")

            # Step 3: OTP verified (or recovery link token_hash) -> enable password reset
            if rec_step == "set_password":
                st.markdown('<div class="card-subtitle">OTP verified! Enter your new password below</div>', unsafe_allow_html=True)

                new_password = st.text_input(
                    "New Password",
                    type="password",
                    placeholder="New Password",
                    label_visibility="collapsed",
                    key="fp_pwd",
                )
                confirm_password = st.text_input(
                    "Confirm New Password",
                    type="password",
                    placeholder="Confirm New Password",
                    label_visibility="collapsed",
                    key="fp_conf",
                )

                if st.button("Reset Password", key="btn_reset_submit", type="primary", use_container_width=True):
                    if rec_token_hash:
                        ok, msg = reset_password_with_token_hash(rec_token_hash, new_password, confirm_password)
                    else:
                        rec_ctx = st.session_state.get("recovery_ctx") or {}
                        ok, msg = complete_password_reset(rec_ctx, new_password, confirm_password)

                    if ok:
                        st.success(f"✅ {msg}")
                        st.session_state.recovery_step = "request"
                        st.session_state.recovery_token_hash = ""
                        st.session_state.recovery_email = ""
                        st.session_state.pop("recovery_ctx", None)
                        st.session_state.pop("recovery_info_msg", None)
                        st.query_params.clear()
                        st.session_state.auth_mode = "signin"
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

                if st.button("← Start over", key="btn_restart_recovery", type="tertiary", use_container_width=True):
                    st.session_state.recovery_step = "request"
                    st.session_state.recovery_token_hash = ""
                    st.session_state.pop("recovery_ctx", None)
                    st.session_state.pop("recovery_info_msg", None)
                    st.rerun()

            # Step 2: Enter OTP from AgriSense email and verify before enabling password reset
            elif rec_step == "verify_otp":
                st.markdown(
                    f'<div class="card-subtitle">Enter the 6-digit OTP sent to <b>{rec_email}</b></div>',
                    unsafe_allow_html=True,
                )

                fp_otp = st.text_input(
                    "Enter OTP",
                    placeholder="Enter 6-Digit OTP",
                    label_visibility="collapsed",
                    key="fp_otp",
                )

                if st.button("Verify OTP", key="btn_verify_otp", type="primary", use_container_width=True):
                    ok, res_ctx = verify_recovery_otp(rec_email, fp_otp)
                    if ok and isinstance(res_ctx, dict):
                        st.session_state.recovery_ctx = res_ctx
                        st.session_state.recovery_step = "set_password"
                        st.session_state.recovery_info_msg = "OTP verified! You can now set your new password."
                        st.rerun()
                    else:
                        st.error(f"❌ {res_ctx}")

                col_rs, col_ch = st.columns([1, 1])
                with col_rs:
                    if st.button("🔄 Resend OTP", key="btn_resend_otp", type="tertiary", use_container_width=True):
                        ok_s, msg_s = send_password_reset(rec_email)
                        if ok_s:
                            st.session_state.recovery_info_msg = msg_s
                            st.rerun()
                        else:
                            st.error(f"❌ {msg_s}")
                with col_ch:
                    if st.button("← Change Email", key="btn_change_email", type="tertiary", use_container_width=True):
                        st.session_state.recovery_step = "request"
                        st.session_state.pop("recovery_info_msg", None)
                        st.rerun()

            # Step 1: Enter Email Address and click Send OTP
            else:
                st.markdown('<div class="card-subtitle">Enter your registered email to receive an OTP</div>', unsafe_allow_html=True)

                fp_identity = st.text_input(
                    "Email Address",
                    value=rec_email,
                    placeholder="Email Address",
                    label_visibility="collapsed",
                    key="fp_id",
                )

                if st.button("Send OTP", key="btn_send_otp", type="primary", use_container_width=True):
                    ok, msg = send_password_reset(fp_identity)
                    if ok:
                        st.session_state.recovery_email = fp_identity.strip().lower()
                        st.session_state.recovery_step = "verify_otp"
                        st.session_state.recovery_info_msg = msg
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

            # Dark, prominent prompt text
            st.markdown('<div class="footer-prompt-text">Remember your password?</div>', unsafe_allow_html=True)

            # Real "Sign In" button with black border directly below the prompt
            if st.button("← Back to Sign In", key="btn_cancel_forgot", type="secondary", use_container_width=True):
                st.session_state.recovery_step = "request"
                st.session_state.recovery_token_hash = ""
                st.session_state.pop("recovery_ctx", None)
                st.session_state.pop("recovery_info_msg", None)
                st.session_state.auth_mode = "signin"
                st.rerun()

    return False
