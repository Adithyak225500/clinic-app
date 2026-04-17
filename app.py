# Install first: pip install streamlit pandas reportlab

import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

st.set_page_config(
    page_title="Avenue Healthcare Ortho and Physio Clinic",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# -------- FORCE LIGHT MODE --------
st.markdown("""
<style>
html, body, .stApp {
    background-color: #f5f7fa !important;
    color: #000000 !important;
}
section.main > div {
    background-color: #f5f7fa !important;
}
section[data-testid="stSidebar"] {
    background-color: #ffffff !important;
}
label, .stTextInput, .stSelectbox, .stNumberInput, .stTextArea {
    color: black !important;
}
</style>
""", unsafe_allow_html=True)

# -------- DATABASE --------
conn = sqlite3.connect("clinic.db", check_same_thread=False)
c = conn.cursor()

# Create table (latest structure)
c.execute('''CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    phone TEXT,
    condition TEXT,
    plan_days INTEGER,
    start_date TEXT,
    sessions_completed INTEGER,
    pain_level INTEGER,
    notes TEXT,
    satisfaction TEXT,
    visits TEXT,
    created_at TEXT
)''')

# Fix old database (adds missing columns safely)
try:
    c.execute("ALTER TABLE patients ADD COLUMN visits TEXT")
except:
    pass

try:
    c.execute("ALTER TABLE patients ADD COLUMN created_at TEXT")
except:
    pass

conn.commit()

# -------- FUNCTIONS --------
def add_patient(data):
    c.execute("""INSERT INTO patients 
                 (name, phone, condition, plan_days, start_date, sessions_completed, pain_level, notes, satisfaction, visits, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", data)
    conn.commit()

def get_patients():
    return pd.read_sql_query("SELECT * FROM patients ORDER BY id DESC", conn)

def update_patient(id, sessions, pain, notes, satisfaction, visits):
    c.execute("""UPDATE patients 
                 SET sessions_completed=?, pain_level=?, notes=?, satisfaction=?, visits=? 
                 WHERE id=?""",
              (sessions, pain, notes, satisfaction, visits, id))
    conn.commit()

# -------- HEADER --------
st.markdown("""
<h1 style='text-align:center;'>Avenue Healthcare</h1>
<h4 style='text-align:center;'>Ortho & Physio Clinic</h4>
""", unsafe_allow_html=True)

st.markdown("---")

# -------- NAV --------
col1, col2, col3, col4 = st.columns(4)

if "page" not in st.session_state:
    st.session_state.page = "Home"

if col1.button("🏠 Home", use_container_width=True):
    st.session_state.page = "Home"
if col2.button("➕ New Patient", use_container_width=True):
    st.session_state.page = "New Patient"
if col3.button("📋 Records", use_container_width=True):
    st.session_state.page = "Records"
if col4.button("📊 Dashboard", use_container_width=True):
    st.session_state.page = "Dashboard"

st.markdown("---")

# -------- HOME --------
if st.session_state.page == "Home":
    st.markdown("""
    ## Welcome to Avenue Healthcare
    ✔ Expert Orthopaedic Care  
    ✔ Advanced Physiotherapy  
    ✔ Faster Recovery Programs
    """)
    st.info("Timings: 9AM - 2PM | 5PM - 9PM")

# -------- NEW PATIENT --------
elif st.session_state.page == "New Patient":
    st.subheader("Add New Patient")

    name = st.text_input("Patient Name")
    phone = st.text_input("Phone Number")
    condition = st.text_input("Condition")
    plan = st.selectbox("Plan Days", [1, 7, 14, 21])
    date = st.date_input("Start Date")

    if st.button("Save Patient", use_container_width=True):
        if name and phone:
            add_patient((name, phone, condition, plan, str(date), 0, 1, "", "", "", str(datetime.now())))
            st.success("Patient added successfully ✅")
        else:
            st.error("Name and Phone required ⚠️")

# -------- RECORDS --------
elif st.session_state.page == "Records":
    st.subheader("Patient Records")

    df = get_patients()

    if not df.empty:

        search = st.text_input("Search by Name or Phone")
        if search:
            df = df[df['name'].str.contains(search, case=False) | df['phone'].str.contains(search, case=False)]

        selected_id = st.selectbox("Select Patient", df["id"])
        patient = df[df["id"] == selected_id].iloc[0]

        st.write("### Patient Details")
        st.write(patient)

        sessions = st.number_input("Sessions Completed", min_value=0, value=int(patient["sessions_completed"]))
        pain = st.slider("Pain Level", 1, 10, int(patient["pain_level"] or 1))
        notes = st.text_area("Notes", patient["notes"])
        satisfaction = st.selectbox("Satisfied", ["", "Yes", "No"])

        # -------- VISIT TRACKING --------
        st.markdown("### Mark Today's Visit")

        today = str(datetime.now().date())
        visits = patient["visits"] if patient["visits"] else ""
        visit_list = visits.split(",") if visits else []

        if st.button("Mark Today Visit"):
            if today not in visit_list:
                visit_list.append(today)
                visits = ",".join(visit_list)

                update_patient(selected_id, sessions, pain, notes, satisfaction, visits)
                st.success("Visit marked successfully ✅")
            else:
                st.warning("Already marked for today ⚠️")

        # -------- UPDATE --------
        if st.button("Update Record", use_container_width=True):
            update_patient(selected_id, sessions, pain, notes, satisfaction, visits)
            st.success("Updated successfully ✅")

        # -------- PDF --------
        st.markdown("### Patient Report")

        if st.button("Generate PDF Report"):
            file_path = "report.pdf"
            doc = SimpleDocTemplate(file_path)
            styles = getSampleStyleSheet()

            content = []
            content.append(Paragraph(f"Patient Name: {patient['name']}", styles['Normal']))
            content.append(Paragraph(f"Phone: {patient['phone']}", styles['Normal']))
            content.append(Paragraph(f"Condition: {patient['condition']}", styles['Normal']))
            content.append(Paragraph(f"Sessions: {sessions}", styles['Normal']))
            content.append(Paragraph(f"Pain Level: {pain}", styles['Normal']))
            content.append(Paragraph(f"Notes: {notes}", styles['Normal']))
            content.append(Paragraph(f"Satisfaction: {satisfaction}", styles['Normal']))

            doc.build(content)

            with open(file_path, "rb") as f:
                st.download_button("Download PDF", f, file_name="report.pdf")

    else:
        st.warning("No records found")

# -------- DASHBOARD --------
elif st.session_state.page == "Dashboard":
    st.subheader("Clinic Dashboard")

    df = get_patients()

    if not df.empty:
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Patients", len(df))
        col2.metric("Satisfied", len(df[df["satisfaction"] == "Yes"]))
        col3.metric("Not Satisfied", len(df[df["satisfaction"] == "No"]))

        st.dataframe(df.head(10))
    else:
        st.warning("No data available")