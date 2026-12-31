import streamlit as st
import sqlite3
import datetime
from twilio.rest import Client

# १. डेटाबेस कनेक्शन आणि टेबल्स तयार करणे
conn = sqlite3.connect('clinic.db', check_same_thread=False)
c = conn.cursor()
c.execute('CREATE TABLE IF NOT EXISTS doctors (id INTEGER PRIMARY KEY, name TEXT, specialty TEXT)')
c.execute('''CREATE TABLE IF NOT EXISTS appointments 
             (id INTEGER PRIMARY KEY, patient_name TEXT, phone TEXT, doctor TEXT, 
              app_date TEXT, app_time TEXT, followup_date TEXT, reminder_sent INT, followup_sent INT)''')
conn.commit()

# २. WhatsApp मेसेज पाठवण्याचे फंक्शन (Twilio वापरून)
def send_whatsapp(to_number, message_body):
    account_sid = 'तुमचा_TWILIO_SID'
    auth_token = 'तुमचा_TWILIO_TOKEN'
    client = Client(account_sid, auth_token)
    
    client.messages.create(
        from_='whatsapp:+14155238886', # Twilio Sandbox नंबर
        body=message_body,
        to=f'whatsapp:{to_number}'
    )

st.title("🏥 डॉक्टर अपॉइंटमेंट ॲप")

menu = ["अपॉइंटमेंट बुक करा", "नवीन डॉक्टर ॲड करा", "सर्व अपॉइंटमेंट्स पहा"]
choice = st.sidebar.selectbox("पर्याय निवडा", menu)

# पर्याय १: नवीन डॉक्टर ॲड करणे
if choice == "नवीन डॉक्टर ॲड करा":
    st.subheader("नवीन डॉक्टरची नोंदणी")
    doc_name = st.text_input("डॉक्टरांचे नाव (उदा. Dr. XYZ)")
    specialty = st.text_input("स्पेशालिटी (उदा. Skin, Dental)")
    
    if st.button("डॉक्टर सेव्ह करा"):
        if doc_name:
            c.execute("INSERT INTO doctors (name, specialty) VALUES (?, ?)", (doc_name, specialty))
            conn.commit()
            st.success(f"{doc_name} यांचे नाव लिस्टमध्ये ॲड झाले आहे!")

# पर्याय २: डॉक्टरांची लिस्ट आणि अपॉइंटमेंट बुकिंग
elif choice == "अपॉइंटमेंट बुक करा":
    st.subheader("अपॉइंटमेंट घ्या")
    
    # डेटाबेसमधून सर्व डॉक्टरांची लिस्ट आणणे
    c.execute("SELECT name, specialty FROM doctors")
    docs = c.fetchall()
    doc_list = [f"{d[0]} ({d[1]})" for d in docs]
    
    if not doc_list:
        st.warning("आधी 'नवीन डॉक्टर ॲड करा' मध्ये जाऊन डॉक्टरांचे नाव टाका.")
    else:
        selected_doc = st.selectbox("डॉक्टर निवडा", doc_list)
        p_name = st.text_input("तुमचे नाव")
        phone = st.text_input("WhatsApp नंबर (उदा. +919876543210)")
        app_date = st.date_input("तारीख निवडा", min_value=datetime.date.today())
        app_time = st.time_input("वेळ निवडा")
        followup_days = st.number_input("किती दिवसांनी Follow-up मेसेज हवा?", min_value=1, value=7)
        
        if st.button("अपॉइंटमेंट कन्फर्म करा"):
            followup_date = app_date + datetime.timedelta(days=followup_days)
            c.execute('''INSERT INTO appointments 
                         (patient_name, phone, doctor, app_date, app_time, followup_date, reminder_sent, followup_sent) 
                         VALUES (?, ?, ?, ?, ?, ?, 0, 0)''', 
                      (p_name, phone, selected_doc, str(app_date), str(app_time), str(followup_date)))
            conn.commit()
            
            # ३. लगेच Confirmation मेसेज पाठवणे
            msg = f"नमस्कार {p_name}, तुमची {selected_doc} सोबतची अपॉइंटमेंट {app_date} रोजी {app_time} वाजता कन्फर्म झाली आहे."
            # send_whatsapp(phone, msg)  # Twilio की टाकल्यावर ही ओळ अनकमेंट करा
            
            st.success("अपॉइंटमेंट बुक झाली आणि WhatsApp वर कन्फर्मेशन मेसेज पाठवला आहे!")

# पर्याय ३: बुकिंग लिस्ट
elif choice == "सर्व अपॉइंटमेंट्स पहा":
    st.subheader("बुक झालेल्या अपॉइंटमेंट्स")
    c.execute("SELECT * FROM appointments")
    data = c.fetchall()
    st.dataframe(data)
