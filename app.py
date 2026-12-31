import streamlit as st
import datetime
import time
import threading
from twilio.rest import Client

# --- 1. TWILIO WHATSAPP CONFIGURATION ---
# Replace these with your actual credentials from Twilio Console
TWILIO_ACCOUNT_SID = "your_account_sid_here"
TWILIO_AUTH_TOKEN = "your_auth_token_here"
TWILIO_WHATSAPP_NUMBER = "whatsapp:+17372508034"  # Twilio Sandbox Number

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

def send_whatsapp_message(to_number, message_body):
    """Sends a WhatsApp message using Twilio."""
    try:
        # Ensure number has country code, e.g., +91 for India
        if not to_number.startswith("+"):
            to_number = "+91" + to_number
            
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=message_body,
            to=f"whatsapp:{to_number}"
        )
        return True
    except Exception as e:
        st.error(f"Failed to send WhatsApp message: {e}")
        return False

def schedule_reminders(patient_name, phone, doctor_name, appt_datetime):
    """Background task to send 10-min reminder and post-visit follow-up."""
    now = datetime.datetime.now()
    
    # Calculate wait time for 10-minute reminder
    reminder_time = appt_datetime - datetime.timedelta(minutes=10)
    wait_seconds = (reminder_time - now).total_seconds()
    
    if wait_seconds > 0:
        time.sleep(wait_seconds)
        send_whatsapp_message(
            phone,
            f"⏰ Reminder: Hi {patient_name}, only 10 minutes left for your appointment with {doctor_name}. Please reach the hospital soon! (Lovkr j hospital la)"
        )
    
    # Wait until 1 hour after appointment for Follow-up message
    followup_time = appt_datetime + datetime.timedelta(hours=1)
    followup_wait = (followup_time - datetime.datetime.now()).total_seconds()
    if followup_wait > 0:
        time.sleep(followup_wait)
        send_whatsapp_message(
            phone,
            f"🏥 Follow-up: Hi {patient_name}, thank you for visiting Ghorpade's Rajmani Healthcare Clinic. How are you feeling now? Reply if you need assistance."
        )

# --- 2. APP STATE (DATABASE SIMULATION) ---
if "doctors" not in st.session_state:
    st.session_state.doctors = ["Dr. Ghorpade", "Dr. Sharma"]

if "appointments" not in st.session_state:
    st.session_state.appointments = []

# --- 3. USER INTERFACE ---
st.set_page_config(page_title="Ghorpade's Rajmani Healthcare Clinic", page_icon="🏥")
st.title("🏥 Ghorpade's Rajmani Healthcare Clinic")

# Create tabs for Patients, Clinic Admin, and Doctor Dashboard
tab1, tab2, tab3 = st.tabs(["📅 Book Appointment", "👨‍⚕️ Doctor Dashboard", "⚙️ Manage Doctors"])

# TAB 1: PATIENT BOOKING
with tab1:
    st.header("Book an Appointment")
    patient_name = st.text_input("Patient Name")
    patient_phone = st.text_input("WhatsApp Number (e.g., 9876543210)")
    selected_doctor = st.selectbox("Select Doctor", st.session_state.doctors)
    
    col1, col2 = st.columns(2)
    with col1:
        appt_date = st.date_input("Date", datetime.date.today())
    with col2:
        appt_time = st.time_input("Time", (datetime.datetime.now() + datetime.timedelta(minutes=15)).time())

    if st.button("Confirm Appointment"):
        if patient_name and patient_phone:
            appt_datetime = datetime.datetime.combine(appt_date, appt_time)
            
            # Save appointment
            st.session_state.appointments.append({
                "patient": patient_name,
                "phone": patient_phone,
                "doctor": selected_doctor,
                "date": appt_date,
                "time": appt_time.strftime("%I:%M %p")
            })
            
            # 1. Send Immediate Confirmation Message
            msg = (f"✅ Appointment Confirmed!\n"
                   f"Patient: {patient_name}\n"
                   f"Doctor: {selected_doctor}\n"
                   f"Date & Time: {appt_date} at {appt_time.strftime('%I:%M %p')}\n"
                   f"- Ghorpade's Rajmani Healthcare Clinic")
            send_whatsapp_message(patient_phone, msg)
            
            # 2. Start Background Thread for 10-min Reminder & Follow-up
            threading.Thread(
                target=schedule_reminders,
                args=(patient_name, patient_phone, selected_doctor, appt_datetime),
                daemon=True
            ).start()
            
            st.success(f"Appointment booked with {selected_doctor}! WhatsApp confirmation sent.")
        else:
            st.warning("Please enter both your name and WhatsApp number.")

# TAB 2: DOCTOR DASHBOARD (Daily Patient Count)
with tab2:
    st.header("Today's Patient Summary")
    today = datetime.date.today()
    todays_appts = [a for a in st.session_state.appointments if a["date"] == today]
    
    st.metric(label="Total Patients Today (All Doctors)", value=len(todays_appts))
    
    st.subheader("Breakdown by Doctor")
    for doc in st.session_state.doctors:
        doc_count = len([a for a in todays_appts if a["doctor"] == doc])
        st.write(f"**{doc}:** {doc_count} patients today")
        
    if todays_appts:
        st.subheader("Patient List")
        st.table(todays_appts)

# TAB 3: ADD / MANAGE DOCTORS
with tab3:
    st.header("Add a New Doctor")
    new_doc = st.text_input("Doctor Name (e.g., Dr. XYZ)")
    if st.button("Add Doctor"):
        if new_doc and new_doc not in st.session_state.doctors:
            st.session_state.doctors.append(new_doc)
            st.success(f"{new_doc} added to the list!")
        else:
            st.warning("Enter a valid, unique doctor name.")
            
    st.subheader("Current Doctors List")
    for d in st.session_state.doctors:
        st.write(f"- {d}")
