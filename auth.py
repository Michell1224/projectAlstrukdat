import streamlit as st

from database import authenticate, register_user


# -------------------- Bagian Login --------------------
def init_session():
    if "user" not in st.session_state:
        st.session_state.user = None
    if "auth_page" not in st.session_state:
        st.session_state.auth_page = "Login"

def show_auth():
    st.markdown('<div class="auth-wrap">', unsafe_allow_html=True)
    st.markdown("<h1 style='text-align:center;color:#312E81'> StudyBuddy</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#64748B'>Jadwal Beres, Hidup lebih lega</p>", unsafe_allow_html=True)

    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            identity = st.text_input("Username atau email", placeholder="Masukkan username/email")
            password = st.text_input("Password", type="password", placeholder="Masukkan password")
            submit = st.form_submit_button("Login", use_container_width=True)
            if submit:
                if not identity.strip() or not password:
                    st.error("Username/email dan password wajib diisi.")
                else:
                    user = authenticate(identity, password)
                    if user:
                        st.session_state.user = user
                        st.success("Login berhasil!")
                        st.rerun()
                    else:
                        st.error("Akun tidak ditemukan atau password salah.")

    with tab_register:
        with st.form("register_form", clear_on_submit=True):
            full_name = st.text_input("Nama lengkap")
            username = st.text_input("Username")
            email = st.text_input("Email")
            new_password = st.text_input("Password", type="password")
            confirm_password = st.text_input("Konfirmasi password", type="password")
            submit_register = st.form_submit_button("Buat Akun", use_container_width=True)
            if submit_register:
                if not all([full_name.strip(), username.strip(), email.strip(), new_password, confirm_password]):
                    st.error("Semua kolom wajib diisi.")
                elif "@" not in email or "." not in email.split("@")[-1]:
                    st.error("Masukkan alamat email yang valid.")
                elif len(username.strip()) < 3:
                    st.error("Username minimal 3 karakter.")
                elif len(new_password) < 8:
                    st.error("Password minimal 8 karakter.")
                elif new_password != confirm_password:
                    st.error("Konfirmasi password tidak sama.")
                else:
                    ok, message = register_user(full_name, username, email, new_password)
                    if ok:
                        st.success(message)
                    else:
                        st.error(message)
    st.markdown("</div>", unsafe_allow_html=True)
