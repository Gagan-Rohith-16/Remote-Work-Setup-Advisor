import streamlit as st
import os
import psutil
import platform
from typing import TypedDict
import google.generativeai as genai

# --- Configuration & Styling ---
st.set_page_config(page_title="Remote Setup", page_icon="💻", layout="centered")

def local_css(file_name):
    try:
        with open(file_name) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass

local_css("style.css")

# --- State Management ---
class AppState(TypedDict):
    step: int
    role: str
    work_type: str
    sys_info: dict
    recommendations: str

if "state" not in st.session_state:
    st.session_state.state = {
        "step": 0,
        "role": "",
        "work_type": "",
        "sys_info": {},
        "recommendations": ""
    }

def move_next():
    st.session_state.state["step"] += 1

# --- System Scan ---
def get_system_compatibility():
    return {
        "OS": platform.system(),
        "Processor": platform.processor(),
        "RAM": f"{round(psutil.virtual_memory().total / (1024**3), 2)} GB",
        "Cores": psutil.cpu_count(logical=False),
        "Battery": f"{psutil.sensors_battery().percent}%" if psutil.sensors_battery() else "Desktop / Plugged",
        "Network": "Connected" if psutil.net_if_stats() else "Disconnected"
    }

# --- AI Logic ---

import google.generativeai as genai

def generate_setup_plan(role, work_type, sys_data):
    try:
        api_key = st.secrets["GOOGLE_API_KEY"]
    except Exception:
        return "❌ GOOGLE_API_KEY missing."

    genai.configure(api_key=api_key)

    # 🔍 Ask Google which models YOU actually have
    available_model = None
    for m in genai.list_models():
        if "generateContent" in m.supported_generation_methods:
            available_model = m.name
            break

    if not available_model:
        return "❌ No text-generation model available for this API key."

    model = genai.GenerativeModel(available_model)

    prompt = f"""
User Role: {role}
Work Type: {work_type}
System Specs: {sys_data}

Act as a Remote Work Environment Architect.
Provide a clean, colorful checklist covering:
1. Hardware recommendations
2. Software & workflow tools
3. Internet & stability tips
"""

    response = model.generate_content(prompt)
    return response.text



# --- UI Flow ---
step = st.session_state.state["step"]

# HOME
if step == 0:
    st.markdown("<h1 style='text-align:center;'>Remote Optimizer</h1>", unsafe_allow_html=True)
    st.write("Let’s configure your ideal remote setup.")

    work_mode = st.radio(
        "Select your work environment:",
        ["Online Class", "Work From Home", "Creative Studio", "Custom Role (Chatbot)"]
    )

    if work_mode == "Custom Role (Chatbot)":
        custom_role = st.text_input("Enter your job title")
        if st.button("Initialize Architecture"):
            st.session_state.state.update({
                "role": custom_role,
                "work_type": "Custom"
            })
            move_next()
            st.rerun()
    else:
        if st.button("Start Setup Process"):
            st.session_state.state.update({
                "role": work_mode,
                "work_type": work_mode
            })
            move_next()
            st.rerun()

# SYSTEM SCAN
elif step == 1:
    st.markdown("### 🔍 System Compatibility Scan")
    st.info("Scanning your device…")

    with st.status("Analyzing hardware…", expanded=True) as status:
        sys_info = get_system_compatibility()
        st.session_state.state["sys_info"] = sys_info
        st.json(sys_info)
        status.update(label="Scan complete", state="complete")

    if st.button("View My Optimized Roadmap"):
        move_next()
        st.rerun()

# RESULTS
elif step == 2:
    st.markdown(f"### 📋 Setup Roadmap for {st.session_state.state['role']}")

    if not st.session_state.state["recommendations"]:
        with st.spinner("AI is designing your setup…"):
            st.session_state.state["recommendations"] = generate_setup_plan(
                st.session_state.state["role"],
                st.session_state.state["work_type"],
                st.session_state.state["sys_info"]
            )

    st.markdown(st.session_state.state["recommendations"])

    if st.button("Restart Analysis"):
        st.session_state.state = {
            "step": 0,
            "role": "",
            "work_type": "",
            "sys_info": {},
            "recommendations": ""
        }
        st.rerun()