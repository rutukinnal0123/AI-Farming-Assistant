import base64
from datetime import date
import os
import requests
import streamlit as st

# ============================================================
# CONFIG & CONSTANTS
# ============================================================

API_URL = "http://127.0.0.1:8000"

KERALA_DISTRICTS = [
    "Thiruvananthapuram",
    "Kollam",
    "Pathanamthitta",
    "Alappuzha",
    "Kottayam",
    "Idukki",
    "Ernakulam",
    "Thrissur",
    "Palakkad",
    "Malappuram",
    "Kozhikode",
    "Wayanad",
    "Kannur",
    "Kasaragod",
]

CROP_STAGES = ["Seedling", "Vegetative", "Flowering", "Harvest"]
SOIL_TYPES = [
    "Laterite Soil",
    "Sandy Loam",
    "Clay Soil",
    "Alluvial Soil",
    "Red Loam",
    "Coastal Sand",
]
IRRIGATION_METHODS = [
    "Drip Irrigation",
    "Sprinkler",
    "Basin / Open Well",
    "Rainfed",
]
ACTIVITY_TYPES = [
    "Irrigation",
    "Fertilizer",
    "Pesticide Spraying",
    "Weeding",
    "Harvesting",
    "Sowing",
]
NAV_KEYS = ["chat", "voice", "farms", "activities", "reminders", "history"]

st.set_page_config(
    page_title="AgriMitra | AI Farming Assistant",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# BILINGUAL TRANSLATIONS (ENGLISH & MALAYALAM)
# ============================================================

TEXT = {
    "English": {
        "brand": "AgriMitra",
        "tagline": "AI Farming Assistant for Kerala Farmers",
        "ui_language": "Language",
        "login": "Login",
        "register": "Register",
        "logout": "Logout",
        "phone": "Phone Number",
        "password": "Password",
        "name": "Full Name",
        "district": "District",
        "village": "Village",
        "pref_language": "Preferred Advisory Language",
        "welcome": "Welcome",
        "login_caption": "Sign in with your registered phone number.",
        "register_caption": "Create a new farmer account.",
        "err_login_fields": "Please enter both phone number and password.",
        "err_login_invalid": "Invalid phone number or password.",
        "err_reg_fields": "Please fill in your name, phone number, and password.",
        "reg_success": "Account created successfully. Please switch to the Login tab.",
        "session_expired": "Your session has expired. Please log in again.",
        "conn_error": "Cannot reach the backend server at http://127.0.0.1:8000. Please ensure it is running.",
        "menu": "Navigation",
        "nav_chat": "🤖 AI Advisor",
        "nav_voice": "🎤 Voice Assistant",
        "nav_farms": "🌱 Farms",
        "nav_activities": "📋 Activities",
        "nav_reminders": "🔔 Reminders",
        "nav_history": "📜 History",
        "active_farm": "Active Farm",
        "no_farms_sidebar": "No farms added yet",
        "no_farms_notice": "No farms registered yet. Add your first farm in the Farms section.",
        # AI Advisor
        "chat_title": "AI Agricultural Advisor",
        "chat_empty": "Ask a question about crops, soil, fertilizers, or pest control — or pick a topic below.",
        "chat_placeholder": "Ask anything about crops, pests, fertilizers, or irrigation...",
        "clear_chat": "Clear Chat",
        "thinking": "Consulting agricultural guides...",
        "quick_questions": [
            "What is the recommended fertilizer schedule for coconut palms?",
            "How to treat yellowing leaves in coconut trees?",
            "How to control rhinoceros beetle and red palm weevil?",
            "Best drip irrigation schedule for summer vegetables?",
        ],
        # Voice Assistant
        "voice_title": "Voice Farming Assistant",
        "voice_subtitle": "Speak in Malayalam or English and listen to the recommendation.",
        "voice_tab_record": "🎙️ Record Voice",
        "voice_tab_upload": "📁 Upload Audio",
        "voice_record_hint": "Click the microphone icon to record your question.",
        "voice_upload_hint": "Upload a recorded audio file (.wav, .mp3, .m4a, .ogg, .webm).",
        "btn_voice_submit": "Get Voice Advice",
        "voice_processing": "Transcribing audio and preparing advice...",
        "recognized_question": "Recognized Question",
        "ai_advice": "AI Advice",
        "audio_reply": "Audio Reply",
        "voice_empty_error": "Could not detect speech in the audio. Please try again clearly.",
        # Farms
        "farms_title": "Farm Management",
        "add_farm_header": "Register a New Farm",
        "farm_name": "Farm Name",
        "crop": "Primary Crop",
        "crop_stage": "Growth Stage",
        "land_size": "Land Size (Acres)",
        "acres": "Acres",
        "soil_type": "Soil Type",
        "irrigation": "Irrigation Method",
        "save_farm": "Save Farm",
        "err_farm_name": "Farm Name is required.",
        "err_crop": "Primary Crop is required.",
        "farm_saved": "Farm registered successfully!",
        "your_farms": "Registered Farms",
        "active_label": "Active",
        "set_active": "Set Active",
        "stages": {
            "Seedling": "Seedling",
            "Vegetative": "Vegetative",
            "Flowering": "Flowering",
            "Harvest": "Harvest",
        },
        "soils": {
            "Laterite Soil": "Laterite Soil",
            "Sandy Loam": "Sandy Loam",
            "Clay Soil": "Clay Soil",
            "Alluvial Soil": "Alluvial Soil",
            "Red Loam": "Red Loam",
            "Coastal Sand": "Coastal Sand",
        },
        "irrigations": {
            "Drip Irrigation": "Drip Irrigation",
            "Sprinkler": "Sprinkler",
            "Basin / Open Well": "Basin / Open Well",
            "Rainfed": "Rainfed",
        },
        # Activities
        "activities_title": "Farm Activities",
        "select_farm_first": "Please register or select an active farm first.",
        "add_activity_header": "Log a Field Activity",
        "activity_type": "Activity Type",
        "activity_date": "Date",
        "activity_desc": "Notes / Quantity",
        "save_activity": "Log Activity",
        "activity_saved": "Activity logged!",
        "err_activity_desc": "Please enter a brief description.",
        "no_activities": "No activities recorded for this farm yet.",
        "filter_type": "Filter by Activity",
        "all": "All",
        "activities_map": {
            "Irrigation": "Irrigation",
            "Fertilizer": "Fertilizer",
            "Pesticide Spraying": "Pesticide Spraying",
            "Weeding": "Weeding",
            "Harvesting": "Harvesting",
            "Sowing": "Sowing",
        },
        # Reminders
        "reminders_title": "Schedule Reminders",
        "add_reminder_header": "Add a Reminder",
        "rem_title": "Title",
        "rem_notes": "Notes",
        "rem_date": "Due Date",
        "save_reminder": "Save Reminder",
        "reminder_saved": "Reminder scheduled!",
        "err_rem_title": "Please enter a reminder title.",
        "no_reminders": "No reminders scheduled for this farm.",
        "status_label": "Status",
        # History
        "history_title": "Conversation History",
        "no_history": "No previous conversations found.",
        "farmer_label": "Farmer",
        "assistant_label": "AgriMitra",
    },
    "Malayalam": {
        "brand": "അഗ്രിമിത്ര",
        "tagline": "കേരളത്തിലെ കർഷകർക്കുള്ള AI കൃഷി സഹായി",
        "ui_language": "ഭാഷ (Language)",
        "login": "ലോഗിൻ",
        "register": "രജിസ്റ്റർ",
        "logout": "ലോഗ്ഔട്ട്",
        "phone": "ഫോൺ നമ്പർ",
        "password": "പാസ്‌വേഡ്",
        "name": "മുഴുവൻ പേര്",
        "district": "ജില്ല",
        "village": "ഗ്രാമം",
        "pref_language": "മുൻഗണനാ ഭാഷ",
        "welcome": "സ്വാഗതം",
        "login_caption": "രജിസ്റ്റർ ചെയ്ത ഫോൺ നമ്പർ ഉപയോഗിച്ച് ലോഗിൻ ചെയ്യുക.",
        "register_caption": "പുതിയ കർഷക അക്കൗണ്ട് തുടങ്ങുക.",
        "err_login_fields": "ഫോൺ നമ്പറും പാസ്‌വേഡും നൽകുക.",
        "err_login_invalid": "തെറ്റായ ഫോൺ നമ്പർ അല്ലെങ്കിൽ പാസ്‌വേഡ്.",
        "err_reg_fields": "പേര്, ഫോൺ നമ്പർ, പാസ്‌വേഡ് എന്നിവ നിർബന്ധമാണ്.",
        "reg_success": "രജിസ്ട്രേഷൻ വിജയിച്ചു. ദയവായി ലോഗിൻ ചെയ്യുക.",
        "session_expired": "ലോഗിൻ സമയം അവസാനിച്ചു. ദയവായി വീണ്ടും ലോഗിൻ ചെയ്യുക.",
        "conn_error": "ബാക്കെൻഡ് സെർവറുമായി (http://127.0.0.1:8000) ബന്ധപ്പെടാനാകുന്നില്ല.",
        "menu": "മെനു",
        "nav_chat": "🤖 AI ഉപദേശകൻ",
        "nav_voice": "🎤 വോയ്സ് സഹായി",
        "nav_farms": "🌱 ഫാമുകൾ",
        "nav_activities": "📋 പ്രവർത്തനങ്ങൾ",
        "nav_reminders": "🔔 ഓർമ്മപ്പെടുത്തലുകൾ",
        "nav_history": "📜 സംഭാഷണ ചരിത്രം",
        "active_farm": "സജീവ ഫാം",
        "no_farms_sidebar": "ഫാമുകൾ ചേർത്തിട്ടില്ല",
        "no_farms_notice": "ഫാമുകളൊന്നും രജിസ്റ്റർ ചെയ്തിട്ടില്ല. 'ഫാമുകൾ' വിഭാഗത്തിൽ ആദ്യത്തെ ഫാം ചേർക്കുക.",
        # AI Advisor
        "chat_title": "AI കാർഷിക ഉപദേശകൻ",
        "chat_empty": "വിളകൾ, മണ്ണ്, വളം, കീടരോഗങ്ങൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കൂ — അല്ലെങ്കിൽ താഴെ ഒന്ന് തിരഞ്ഞെടുക്കൂ.",
        "chat_placeholder": "വിളകൾ, വളപ്രയോഗം, കീടരോഗങ്ങൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കൂ...",
        "clear_chat": "ചാറ്റ് മായ്ക്കുക",
        "thinking": "കാർഷിക വിവരങ്ങൾ പരിശോധിക്കുന്നു...",
        "quick_questions": [
            "തെങ്ങിന് നൽകേണ്ട വളപ്രയോഗ ക്രമം എന്താണ്?",
            "തെങ്ങിന്റെ ഓലകൾ മഞ്ഞളിക്കുന്നത് എങ്ങനെ തടയാം?",
            "ചെല്ലി, കാണ്ടാമൃഗ വണ്ട് എന്നിവയെ എങ്ങനെ നിയന്ത്രിക്കാം?",
            "വേനൽക്കാലത്ത് പച്ചക്കറികൾക്ക് തുള്ളിനന എങ്ങനെ നൽകണം?",
        ],
        # Voice Assistant
        "voice_title": "വോയ്സ് കൃഷി സഹായി",
        "voice_subtitle": "മലയാളത്തിലോ ഇംഗ്ലീഷിലോ സംസാരിച്ച് ശബ്ദരൂപത്തിൽ മറുപടി കേൾക്കൂ.",
        "voice_tab_record": "🎙️ ശബ്ദം റെക്കോർഡ് ചെയ്യുക",
        "voice_tab_upload": "📁 ഓഡിയോ അപ്‌ലോഡ് ചെയ്യുക",
        "voice_record_hint": "ചോദ്യം റെക്കോർഡ് ചെയ്യാൻ മൈക്രോഫോൺ ബട്ടൺ ക്ലിക്ക് ചെയ്യുക.",
        "voice_upload_hint": "ഓഡിയോ ഫയൽ അപ്‌ലോഡ് ചെയ്യുക (.wav, .mp3, .m4a, .ogg, .webm).",
        "btn_voice_submit": "നിർദ്ദേശം നേടുക",
        "voice_processing": "ശബ്ദം പരിശോധിച്ച് നിർദ്ദേശം തയ്യാറാക്കുന്നു...",
        "recognized_question": "തിരിച്ചറിഞ്ഞ ചോദ്യം",
        "ai_advice": "AI കൃഷി ഉപദേശം",
        "audio_reply": "ശബ്ദ മറുപടി",
        "voice_empty_error": "ശബ്ദം വ്യക്തമായില്ല. ദയവായി വീണ്ടും ശ്രമിക്കുക.",
        # Farms
        "farms_title": "ഫാം വിവരങ്ങൾ",
        "add_farm_header": "പുതിയ ഫാം രജിസ്റ്റർ ചെയ്യുക",
        "farm_name": "ഫാമിന്റെ പേര്",
        "crop": "പ്രധാന വിള",
        "crop_stage": "വളർച്ചാ ഘട്ടം",
        "land_size": "സ്ഥലത്തിന്റെ അളവ് (ഏക്കർ)",
        "acres": "ഏക്കർ",
        "soil_type": "മണ്ണിന്റെ തരം",
        "irrigation": "നന രീതി",
        "save_farm": "ഫാം സേവ് ചെയ്യുക",
        "err_farm_name": "ഫാമിന്റെ പേര് നൽകേണ്ടതാണ്.",
        "err_crop": "വിളയുടെ പേര് നൽകേണ്ടതാണ്.",
        "farm_saved": "ഫാം വിജയകരമായി ചേർത്തു!",
        "your_farms": "നിങ്ങളുടെ ഫാമുകൾ",
        "active_label": "സജീവം",
        "set_active": "സജീവമാക്കുക",
        "stages": {
            "Seedling": "തൈ ഘട്ടം",
            "Vegetative": "വളർച്ചാ ഘട്ടം",
            "Flowering": "പൂവിടുന്ന ഘട്ടം",
            "Harvest": "വിളവെടുപ്പ് ഘട്ടം",
        },
        "soils": {
            "Laterite Soil": "ചെങ്കൽ മണ്ണ്",
            "Sandy Loam": "മണൽ കലർന്ന മണ്ണ്",
            "Clay Soil": "കളിമണ്ണ്",
            "Alluvial Soil": "എക്കൽ മണ്ണ്",
            "Red Loam": "ചെമ്മണ്ണ്",
            "Coastal Sand": "തീരദേശ മണൽ",
        },
        "irrigations": {
            "Drip Irrigation": "തുള്ളിനന",
            "Sprinkler": "സ്പ്രിങ്ക്ലർ",
            "Basin / Open Well": "തടം നനയ്ക്കൽ / കിണർ",
            "Rainfed": "മഴയെ ആശ്രയിച്ച്",
        },
        # Activities
        "activities_title": "ഫാം പ്രവർത്തനങ്ങൾ",
        "select_farm_first": "ദയവായി ആദ്യം ഒരു ഫാം ചേർക്കുകയോ തിരഞ്ഞെടുക്കുകയോ ചെയ്യുക.",
        "add_activity_header": "പുതിയ പ്രവർത്തനം രേഖപ്പെടുത്തുക",
        "activity_type": "പ്രവർത്തന തരം",
        "activity_date": "തീയതി",
        "activity_desc": "വിവരണം / അളവ്",
        "save_activity": "പ്രവർത്തനം സേവ് ചെയ്യുക",
        "activity_saved": "പ്രവർത്തനം രേഖപ്പെടുത്തി!",
        "err_activity_desc": "ദയവായി ചെറിയൊരു വിവരണം നൽകുക.",
        "no_activities": "ഈ ഫാമിനായി പ്രവർത്തനങ്ങളൊന്നും രേഖപ്പെടുത്തിയിട്ടില്ല.",
        "filter_type": "തരം തിരിച്ച് കാണുക",
        "all": "എല്ലാം",
        "activities_map": {
            "Irrigation": "നനയ്ക്കൽ",
            "Fertilizer": "വളപ്രയോഗം",
            "Pesticide Spraying": "കീടനാശിനി പ്രയോഗം",
            "Weeding": "കളപറിക്കൽ",
            "Harvesting": "വിളവെടുപ്പ്",
            "Sowing": "നടീൽ",
        },
        # Reminders
        "reminders_title": "ഓർമ്മപ്പെടുത്തലുകൾ",
        "add_reminder_header": "പുതിയ ഓർമ്മപ്പെടുത്തൽ ചേർക്കുക",
        "rem_title": "തലക്കെട്ട്",
        "rem_notes": "കുറിപ്പ്",
        "rem_date": "തീയതി",
        "save_reminder": "ഓർമ്മപ്പെടുത്തൽ സേവ് ചെയ്യുക",
        "reminder_saved": "ഓർമ്മപ്പെടുത്തൽ ചേർത്തു!",
        "err_rem_title": "ഓർമ്മപ്പെടുത്തലിന് ഒരു തലക്കെട്ട് നൽകുക.",
        "no_reminders": "ഈ ഫാമിനായി ഓർമ്മപ്പെടുത്തലുകളൊന്നും ഇല്ല.",
        "status_label": "അവസ്ഥ",
        # History
        "history_title": "സംഭാഷണ ചരിത്രം",
        "no_history": "മുൻ സംഭാഷണങ്ങളൊന്നും കണ്ടെത്തിയില്ല.",
        "farmer_label": "കർഷകൻ",
        "assistant_label": "അഗ്രിമിത്ര",
    },
}

# ============================================================
# SESSION STATE & API HELPERS
# ============================================================

DEFAULTS = {
    "token": None,
    "logged_in": False,
    "farmer_id": None,
    "farmer_name": "",
    "district": "Ernakulam",
    "village": "",
    "language": "English",
    "ui_language": "English",
    "selected_farm_id": None,
    "selected_farm_name": "",
    "nav_page": "chat",
    "chat_messages": [],
    "pending_prompt": None,
    "voice_result": None,
    "weather_cache": {},
}

for key, val in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = val


def reset_session():
    for key, val in DEFAULTS.items():
        if key != "ui_language":
            st.session_state[key] = [] if isinstance(val, list) else ({} if isinstance(val, dict) else val)


def auth_headers() -> dict:
    return {"Authorization": f"Bearer {st.session_state.token}"}


def extract_error(response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict) and "detail" in payload:
            return str(payload["detail"])
    except Exception:
        pass
    return response.text or f"HTTP {response.status_code}"


def api_request(method: str, path: str, show_errors: bool = True, **kwargs):
    t = TEXT[st.session_state.ui_language]
    try:
        kwargs.setdefault("timeout", 45)
        resp = requests.request(method, f"{API_URL}{path}", **kwargs)
        if resp.status_code == 401 and st.session_state.logged_in:
            reset_session()
            st.warning(t["session_expired"])
            st.rerun()
        return resp
    except requests.exceptions.ConnectionError:
        if show_errors:
            st.error(t["conn_error"])
        return None
    except requests.exceptions.RequestException as exc:
        if show_errors:
            st.error(f"Request failed: {exc}")
        return None


def translate_option(value: str, mapping: dict) -> str:
    return mapping.get(value, value)


# ============================================================
# SIDEBAR
# ============================================================

T = TEXT[st.session_state.ui_language]

with st.sidebar:
    st.title(f"🌾 {T['brand']}")
    st.caption(T["tagline"])

    lang_choice = st.selectbox(
        T["ui_language"],
        options=["English", "Malayalam"],
        format_func=lambda x: "English" if x == "English" else "മലയാളം",
        index=0 if st.session_state.ui_language == "English" else 1,
    )
    if lang_choice != st.session_state.ui_language:
        st.session_state.ui_language = lang_choice
        st.rerun()

    T = TEXT[st.session_state.ui_language]

    if st.session_state.logged_in:
        st.divider()
        st.markdown(f"**👤 {st.session_state.farmer_name}**")
        location_parts = [p for p in [st.session_state.village, st.session_state.district] if p]
        if location_parts:
            st.caption(f"📍 {', '.join(location_parts)}")

        farms_resp = api_request(
            "GET",
            f"/farmers/{st.session_state.farmer_id}/farms",
            headers=auth_headers(),
            show_errors=False,
        )
        farms = farms_resp.json() if (farms_resp is not None and farms_resp.status_code == 200) else []

        if farms:
            farm_ids = [f["id"] for f in farms]
            farm_map = {f["id"]: f for f in farms}
            default_idx = farm_ids.index(st.session_state.selected_farm_id) if st.session_state.selected_farm_id in farm_ids else 0
            chosen_farm_id = st.selectbox(
                T["active_farm"],
                options=farm_ids,
                index=default_idx,
                format_func=lambda fid: f"{farm_map[fid]['farm_name']} ({farm_map[fid].get('crop', '')})",
            )
            st.session_state.selected_farm_id = chosen_farm_id
            st.session_state.selected_farm_name = farm_map[chosen_farm_id]["farm_name"]
            active_farm = farm_map[chosen_farm_id]
        else:
            st.session_state.selected_farm_id = None
            st.session_state.selected_farm_name = ""
            active_farm = None
            st.caption(f"🌱 {T['no_farms_sidebar']}")

        st.divider()

        selected_nav = st.radio(
            T["menu"],
            options=NAV_KEYS,
            index=NAV_KEYS.index(st.session_state.nav_page) if st.session_state.nav_page in NAV_KEYS else 0,
            format_func=lambda k: T[f"nav_{k}"],
            key=f"nav_radio_{st.session_state.ui_language}",
        )
        st.session_state.nav_page = selected_nav

        st.divider()
        if st.button(f"🚪 {T['logout']}", key="logout_btn", use_container_width=True):
            reset_session()
            st.rerun()
    else:
        farms = []
        active_farm = None


# ============================================================
# AUTHENTICATION VIEW (LOGIN & REGISTER)
# ============================================================

if not st.session_state.logged_in:
    _, col_main, _ = st.columns([1, 2, 1])
    with col_main:
        st.header(f"🌾 {T['brand']}")
        st.caption(T["tagline"])

        tab_login, tab_register = st.tabs([T["login"], T["register"]])

        with tab_login:
            st.write(T["login_caption"])
            with st.form("login_form"):
                phone = st.text_input(T["phone"], placeholder="9876543210")
                password = st.text_input(T["password"], type="password")
                submit_login = st.form_submit_button(T["login"], type="primary", use_container_width=True)

            if submit_login:
                if not phone.strip() or not password.strip():
                    st.warning(T["err_login_fields"])
                else:
                    resp = api_request(
                        "POST",
                        "/auth/login",
                        json={"phone": phone.strip(), "password": password},
                    )
                    if resp is not None and resp.status_code == 200:
                        data = resp.json()
                        farmer = data["farmer"]
                        st.session_state.token = data["access_token"]
                        st.session_state.logged_in = True
                        st.session_state.farmer_id = farmer["id"]
                        st.session_state.farmer_name = farmer["name"]
                        st.session_state.district = farmer.get("district") or "Ernakulam"
                        st.session_state.village = farmer.get("village") or ""
                        st.session_state.language = farmer.get("language") or "English"
                        st.session_state.nav_page = "chat"
                        st.rerun()
                    elif resp is not None:
                        st.error(T["err_login_invalid"])

        with tab_register:
            st.write(T["register_caption"])
            with st.form("register_form", clear_on_submit=True):
                reg_name = st.text_input(T["name"])
                reg_phone = st.text_input(T["phone"])
                reg_pass = st.text_input(T["password"], type="password")
                c1, c2 = st.columns(2)
                with c1:
                    reg_district = st.selectbox(T["district"], KERALA_DISTRICTS, index=6)
                with c2:
                    reg_village = st.text_input(T["village"])
                reg_lang = st.selectbox(T["pref_language"], ["English", "Malayalam"])
                submit_reg = st.form_submit_button(T["register"], type="primary", use_container_width=True)

            if submit_reg:
                if not reg_name.strip() or not reg_phone.strip() or not reg_pass.strip():
                    st.warning(T["err_reg_fields"])
                else:
                    resp = api_request(
                        "POST",
                        "/farmers",
                        json={
                            "name": reg_name.strip(),
                            "phone": reg_phone.strip(),
                            "password": reg_pass,
                            "district": reg_district,
                            "village": reg_village.strip() or reg_district,
                            "language": reg_lang,
                        },
                    )
                    if resp is not None and resp.status_code == 200:
                        st.success(T["reg_success"])
                    elif resp is not None:
                        st.error(extract_error(resp))

    st.stop()


# ============================================================
# OPTIONAL LIVE WEATHER HELPER (SILENT FALLBACK IF UNAVAILABLE)
# ============================================================

def get_cached_weather(district_name: str):
    if district_name in st.session_state.weather_cache:
        return st.session_state.weather_cache[district_name]
    resp = api_request("GET", f"/weather/{district_name}", show_errors=False)
    if resp is not None and resp.status_code == 200:
        data = resp.json()
        st.session_state.weather_cache[district_name] = data
        return data
    st.session_state.weather_cache[district_name] = None
    return None


# ============================================================
# PAGE 1: AI ADVISOR
# ============================================================

page = st.session_state.nav_page

if page == "chat":
    head_c1, head_c2 = st.columns([4, 1])
    with head_c1:
        st.header(f"🤖 {T['chat_title']}")
    with head_c2:
        if st.session_state.chat_messages and st.button(T["clear_chat"], use_container_width=True):
            st.session_state.chat_messages = []
            st.rerun()

    # Compact, clean 1-line context caption
    context_items = []
    if active_farm:
        stage_lbl = translate_option(active_farm.get("crop_stage", "Seedling"), T["stages"])
        context_items.append(f"🌱 {active_farm['farm_name']} ({active_farm.get('crop', '')} · {stage_lbl})")
    weather = get_cached_weather(st.session_state.district or "Ernakulam")
    if weather:
        context_items.append(
            f"⛅ {st.session_state.district}: {weather.get('temperature', '')}°C, {weather.get('humidity', '')}%"
        )
    if context_items:
        st.caption("  |  ".join(context_items))

    # Starter questions shown only before conversation begins
    if not st.session_state.chat_messages and not st.session_state.pending_prompt:
        st.info(T["chat_empty"])
        q_cols = st.columns(2)
        for idx, question_text in enumerate(T["quick_questions"]):
            with q_cols[idx % 2]:
                if st.button(question_text, key=f"starter_{idx}", use_container_width=True):
                    st.session_state.pending_prompt = question_text
                    st.rerun()
    else:
        for msg in st.session_state.chat_messages:
            avatar = "🧑‍🌾" if msg["role"] == "user" else "🌾"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])

    typed_prompt = st.chat_input(T["chat_placeholder"])
    active_prompt = typed_prompt or st.session_state.pending_prompt
    if st.session_state.pending_prompt:
        st.session_state.pending_prompt = None

    if active_prompt:
        st.session_state.chat_messages.append({"role": "user", "content": active_prompt})
        with st.chat_message("user", avatar="🧑‍🌾"):
            st.markdown(active_prompt)

        payload = {"message": active_prompt}
        if st.session_state.selected_farm_id is not None:
            payload["farm_id"] = st.session_state.selected_farm_id

        with st.chat_message("assistant", avatar="🌾"):
            with st.spinner(T["thinking"]):
                resp = api_request(
                    "POST",
                    "/chat/",
                    headers=auth_headers(),
                    json=payload,
                )
            if resp is not None and resp.status_code == 200:
                answer = resp.json().get("answer", "")
                st.session_state.chat_messages.append({"role": "assistant", "content": answer})
                st.rerun()
            elif resp is not None:
                st.error(extract_error(resp))


# ============================================================
# PAGE 2: VOICE ASSISTANT
# ============================================================

elif page == "voice":
    st.header(f"🎤 {T['voice_title']}")
    st.caption(T["voice_subtitle"])

    v_tab_rec, v_tab_up = st.tabs([T["voice_tab_record"], T["voice_tab_upload"]])
    audio_source = None

    with v_tab_rec:
        st.write(T["voice_record_hint"])
        rec_audio = st.audio_input(T["voice_record_hint"], label_visibility="collapsed", key="voice_rec")
        if rec_audio is not None:
            audio_source = rec_audio

    with v_tab_up:
        st.write(T["voice_upload_hint"])
        up_audio = st.file_uploader(
            T["voice_upload_hint"],
            type=["wav", "mp3", "m4a", "ogg", "webm"],
            label_visibility="collapsed",
            key="voice_up",
        )
        if up_audio is not None:
            audio_source = up_audio

    if audio_source is not None:
        audio_bytes = audio_source.getvalue()
        if len(audio_bytes) > 0:
            st.audio(audio_bytes)
            if st.button(T["btn_voice_submit"], type="primary"):
                with st.spinner(T["voice_processing"]):
                    filename = getattr(audio_source, "name", "recording.wav") or "recording.wav"
                    mime = getattr(audio_source, "type", None) or "audio/wav"
                    form_data = {}
                    if st.session_state.selected_farm_id is not None:
                        form_data["farm_id"] = str(st.session_state.selected_farm_id)

                    resp = api_request(
                        "POST",
                        "/chat/voice",
                        headers=auth_headers(),
                        files={"audio": (filename, audio_bytes, mime)},
                        data=form_data,
                    )

                if resp is not None and resp.status_code == 200:
                    st.session_state.voice_result = resp.json()
                elif resp is not None:
                    st.error(extract_error(resp))

    result = st.session_state.voice_result
    if result:
        st.divider()
        question_txt = result.get("question", "").strip()
        answer_txt = result.get("answer", "").strip()

        if not question_txt and not answer_txt:
            st.warning(T["voice_empty_error"])
        else:
            with st.container(border=True):
                st.subheader(T["recognized_question"])
                st.write(question_txt)

                st.subheader(T["ai_advice"])
                st.markdown(answer_txt)

                audio_b64 = result.get("audio_base64")
                audio_file = result.get("audio_file")
                if audio_b64:
                    st.subheader(T["audio_reply"])
                    st.audio(base64.b64decode(audio_b64), format="audio/mp3")
                elif audio_file and os.path.exists(audio_file):
                    st.subheader(T["audio_reply"])
                    st.audio(audio_file)


# ============================================================
# PAGE 3: FARMS
# ============================================================

elif page == "farms":
    st.header(f"🌱 {T['farms_title']}")

    if farms:
        st.subheader(T["your_farms"])
        for farm in farms:
            is_active = farm["id"] == st.session_state.selected_farm_id
            stage_disp = translate_option(farm.get("crop_stage", "Seedling"), T["stages"])
            soil_disp = translate_option(farm.get("soil_type", "Laterite Soil"), T["soils"])
            irrig_disp = translate_option(farm.get("irrigation", "Rainfed"), T["irrigations"])

            with st.container(border=True):
                top_c1, top_c2 = st.columns([4, 1])
                with top_c1:
                    title_suffix = f" · **{T['active_label']}**" if is_active else ""
                    st.markdown(f"### {farm['farm_name']}{title_suffix}")
                with top_c2:
                    if not is_active and st.button(T["set_active"], key=f"act_{farm['id']}", use_container_width=True):
                        st.session_state.selected_farm_id = farm["id"]
                        st.session_state.selected_farm_name = farm["farm_name"]
                        st.rerun()

                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric(T["crop"], farm.get("crop") or "-")
                m2.metric(T["crop_stage"], stage_disp)
                m3.metric(T["land_size"], f"{farm.get('land_size', 0)} {T['acres']}")
                m4.metric(T["soil_type"], soil_disp)
                m5.metric(T["irrigation"], irrig_disp)
    else:
        st.info(T["no_farms_notice"])

    with st.expander(f"➕ {T['add_farm_header']}", expanded=(len(farms) == 0)):
        with st.form("add_farm_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                f_name = st.text_input(T["farm_name"], placeholder="e.g. Green Valley")
                f_crop = st.text_input(T["crop"], placeholder="e.g. Coconut, Banana, Paddy")
                f_size = st.number_input(T["land_size"], min_value=0.1, max_value=500.0, value=1.0, step=0.5)
            with c2:
                f_stage = st.selectbox(
                    T["crop_stage"],
                    options=CROP_STAGES,
                    format_func=lambda s: T["stages"].get(s, s),
                )
                f_soil = st.selectbox(
                    T["soil_type"],
                    options=SOIL_TYPES,
                    format_func=lambda s: T["soils"].get(s, s),
                )
                f_irrig = st.selectbox(
                    T["irrigation"],
                    options=IRRIGATION_METHODS,
                    format_func=lambda s: T["irrigations"].get(s, s),
                )

            if st.form_submit_button(T["save_farm"], type="primary"):
                if not f_name.strip():
                    st.error(T["err_farm_name"])
                elif not f_crop.strip():
                    st.error(T["err_crop"])
                else:
                    resp = api_request(
                        "POST",
                        "/farms",
                        headers=auth_headers(),
                        json={
                            "farm_name": f_name.strip(),
                            "crop": f_crop.strip(),
                            "crop_stage": f_stage,
                            "land_size": float(f_size),
                            "soil_type": f_soil,
                            "irrigation": f_irrig,
                        },
                    )
                    if resp is not None and resp.status_code == 200:
                        created = resp.json()
                        st.session_state.selected_farm_id = created.get("id")
                        st.session_state.selected_farm_name = created.get("farm_name", f_name.strip())
                        st.success(T["farm_saved"])
                        st.rerun()
                    elif resp is not None:
                        st.error(extract_error(resp))


# ============================================================
# PAGE 4: ACTIVITIES
# ============================================================

elif page == "activities":
    st.header(f"📋 {T['activities_title']}")

    if st.session_state.selected_farm_id is None:
        st.info(T["select_farm_first"])
    else:
        st.caption(f"🌱 {T['active_farm']}: {st.session_state.selected_farm_name}")

        with st.expander(f"➕ {T['add_activity_header']}", expanded=False):
            with st.form("add_activity_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    a_type = st.selectbox(
                        T["activity_type"],
                        options=ACTIVITY_TYPES,
                        format_func=lambda a: T["activities_map"].get(a, a),
                    )
                    a_date = st.date_input(T["activity_date"], value=date.today())
                with c2:
                    a_desc = st.text_area(T["activity_desc"], placeholder="e.g. Applied 2kg organic manure per palm")

                if st.form_submit_button(T["save_activity"], type="primary"):
                    if not a_desc.strip():
                        st.warning(T["err_activity_desc"])
                    else:
                        resp = api_request(
                            "POST",
                            "/activities",
                            headers=auth_headers(),
                            json={
                                "farm_id": st.session_state.selected_farm_id,
                                "activity_type": a_type,
                                "description": a_desc.strip(),
                                "activity_date": str(a_date),
                            },
                        )
                        if resp is not None and resp.status_code == 200:
                            st.success(T["activity_saved"])
                            st.rerun()
                        elif resp is not None:
                            st.error(extract_error(resp))

        resp = api_request(
            "GET",
            f"/farms/{st.session_state.selected_farm_id}/activities",
            headers=auth_headers(),
        )

        if resp is not None and resp.status_code == 200:
            activities = resp.json()
            if not activities:
                st.info(T["no_activities"])
            else:
                unique_types = ["All"] + sorted({a.get("activity_type") or "Activity" for a in activities})
                selected_filter = st.selectbox(
                    T["filter_type"],
                    options=unique_types,
                    format_func=lambda x: T["all"] if x == "All" else translate_option(x, T["activities_map"]),
                )

                for act in reversed(activities):
                    act_type = act.get("activity_type") or "Activity"
                    if selected_filter != "All" and act_type != selected_filter:
                        continue
                    with st.container(border=True):
                        c1, c2 = st.columns([4, 1])
                        with c1:
                            st.markdown(f"**{translate_option(act_type, T['activities_map'])}**")
                            if act.get("description"):
                                st.write(act["description"])
                        with c2:
                            if act.get("activity_date"):
                                st.caption(f"📅 {act['activity_date']}")


# ============================================================
# PAGE 5: REMINDERS
# ============================================================

elif page == "reminders":
    st.header(f"🔔 {T['reminders_title']}")

    if st.session_state.selected_farm_id is None:
        st.info(T["select_farm_first"])
    else:
        st.caption(f"🌱 {T['active_farm']}: {st.session_state.selected_farm_name}")

        with st.expander(f"➕ {T['add_reminder_header']}", expanded=False):
            with st.form("add_reminder_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    r_title = st.text_input(T["rem_title"], placeholder="e.g. Second fertilizer application")
                    r_date = st.date_input(T["rem_date"], value=date.today())
                with c2:
                    r_notes = st.text_area(T["rem_notes"], placeholder="Details or dosage notes")

                if st.form_submit_button(T["save_reminder"], type="primary"):
                    if not r_title.strip():
                        st.warning(T["err_rem_title"])
                    else:
                        resp = api_request(
                            "POST",
                            "/reminders",
                            headers=auth_headers(),
                            json={
                                "farm_id": st.session_state.selected_farm_id,
                                "title": r_title.strip(),
                                "message": r_notes.strip(),
                                "due_date": str(r_date),
                            },
                        )
                        if resp is not None and resp.status_code == 200:
                            st.success(T["reminder_saved"])
                            st.rerun()
                        elif resp is not None:
                            st.error(extract_error(resp))

        resp = api_request(
            "GET",
            f"/farms/{st.session_state.selected_farm_id}/reminders",
            headers=auth_headers(),
        )

        if resp is not None and resp.status_code == 200:
            reminders = resp.json()
            if not reminders:
                st.info(T["no_reminders"])
            else:
                for rem in reversed(reminders):
                    due_str = rem.get("due_date") or rem.get("reminder_date") or ""
                    note_str = rem.get("message") or rem.get("description") or ""
                    status_str = rem.get("status") or "Pending"
                    with st.container(border=True):
                        c1, c2 = st.columns([4, 1])
                        with c1:
                            st.markdown(f"**📌 {rem.get('title', 'Reminder')}**")
                            if note_str:
                                st.write(note_str)
                        with c2:
                            if due_str:
                                st.caption(f"📅 {due_str}")
                            st.caption(f"{T['status_label']}: {status_str}")


# ============================================================
# PAGE 6: HISTORY
# ============================================================

elif page == "history":
    st.header(f"📜 {T['history_title']}")

    resp = api_request(
        "GET",
        f"/farmers/{st.session_state.farmer_id}/chat-history",
        headers=auth_headers(),
    )

    if resp is not None and resp.status_code == 200:
        chats = resp.json()
        if not chats:
            st.info(T["no_history"])
        else:
            for chat in chats:
                q_text = chat.get("question") or "Inquiry"
                a_text = chat.get("answer") or ""
                with st.expander(q_text[:100]):
                    st.markdown(f"**{T['farmer_label']}:** {q_text}")
                    st.markdown(f"**{T['assistant_label']}:**\n\n{a_text}")
                    if chat.get("created_at"):
                        st.caption(f"🕒 {chat['created_at']}")
