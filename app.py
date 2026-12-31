import streamlit as st
from twilio.rest import Client
import datetime

# पेज सेटअप
st.set_page_config(page_title="NUMBER AALA — Rajmani Healthcare Clinic", page_icon="🏥")

st.title("🏥 NUMBER AALA")
st.subheader("Rajmani Healthcare Clinic Appointments")

# Twilio Credentials (Streamlit Secrets मधून घ्यावेत)
TWILIO_SID = st.secrets["ACff8fe9829f623b09e1163506beb7a31c"]
TWILIO_TOKEN = st.secrets["34c05b3a499328d1c9fb7873e2f0dda7"]
TWILIO_WHATSAPP = "whatsapp:+17372508034" # तुमचा Twilio Sandbox नंबर

# डॉक्टरांची यादी (सेशन स्टेटमध्ये साठवणे)
if "doctors" not in st.session_state:
    st.session_state.doctors = ["Dr. Rajmani (General Physician)", "Dr. Sharma (Pediatrician)"]

if "appointments" not in st.session_state:
    st.session_state.appointments = []

# नवीन डॉक्टर जोडण्यासाठी साईडबार
with st.sidebar:
    st.header("👨‍⚕️ डॉक्टर मॅनेजमेंट")
    new_doc = st.text_input("नवीन डॉक्टरचे नाव आणि स्पेशालिटी")
    if st.button("डॉक्टर ॲड करा") and new_doc:
        st.session_state.doctors.append(new_doc)
        st.success(f"{new_doc} यादीत जोडले गेले!")

# अपॉइंटमेंट बुकिंग फॉर्म
with st.form("booking_form"):
    patient_name = st.text_input("रुग्णाचे पूर्ण नाव")
    patient_phone = st.text_input("व्हॉट्सॲप मोबाईल नंबर (उदा. +919876543210)")
    selected_doctor = st.selectbox("डॉक्टर निवडा", st.session_state.doctors)
    app_date = st.date_input("तारीख निवडा", datetime.date.today())
    app_time = st.time_input("वेळ निवडा")
    
    submit = st.form_submit_button("अपॉइंटमेंट बुक करा")

if submit:
    if patient_name and patient_phone:
        token_no = len(st.session_state.appointments) + 1
        booking_info = {
            "Token": token_no,
            "Patient": patient_name,
            "Phone": patient_phone,
            "Doctor": selected_doctor,
            "Date": str(app_date),
            "Time": str(app_time)
        }
        st.session_state.appointments.append(booking_info)
        
        # व्हॉट्सॲप मेसेज पाठवणे
        try:
            client = Client(TWILIO_SID, TWILIO_TOKEN)
            msg_body = (
                f"नमस्कार {patient_name},\n"
                f"*NUMBER AALA — Rajmani Healthcare Clinic* मध्ये तुमची अपॉइंटमेंट बुक झाली आहे.\n"
                f"🔢 टोकन नंबर: *{token_no}*\n"
                f"👨‍⚕️ डॉक्टर: {selected_doctor}\n"
                f"📅 तारीख व वेळ: {app_date} | {app_time}"
            )
            client.messages.create(
                from_=TWILIO_WHATSAPP,
                body=msg_body,
                to=f"whatsapp:{patient_phone}"
            )
            st.success(f"✅ बुकिंग यशस्वी! तुमचा टोकन नंबर {token_no} आहे. व्हॉट्सॲपवर मेसेज पाठवला आहे.")
        except Exception as e:
            st.error(f"बुकिंग झाले, पण व्हॉट्सॲप मेसेजमध्ये त्रुटी आली: {e}")
    else:
        st.warning("कृपया रुग्णाचे नाव आणि मोबाईल नंबर टाका.")

# आजच्या अपॉइंटमेंट्सची यादी
if st.session_state.appointments:
    st.divider()
    st.subheader("📋 आजची अपॉइंटमेंट यादी")
    st.table(st.session_state.appointments)
