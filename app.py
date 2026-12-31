import streamlit as st
import sqlite3
import datetime
from twilio.rest import Client

# १. डेटाबेस कनेक्शन आणि टेबल्स तयार करणे (आता यात doc_phone सुद्धा आहे)
conn = sqlite3.connect('clinic.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS doctors 
             (id INTEGER PRIMARY KEY, name TEXT, specialty TEXT, doc_phone TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS appointments 
             (id INTEGER PRIMARY KEY, patient_name TEXT, phone TEXT, doctor TEXT, 
              app_date TEXT, app_time TEXT, followup_date TEXT, reminder_sent INT, followup_sent INT)''')
conn.commit()

# २. WhatsApp मेसेज पाठवण्याचे फंक्शन
def send_whatsapp(to_number, message_body):
    # खाली तुमच्या Twilio डॅशबोर्डवरील खऱ्या कीज टाका
    account_sid = 'तुमचा_TWILIO_ACCOUNT_SID' 
    auth_token = 'तुमचा_TWILIO_AUTH_TOKEN'
    
    try:
        client = Client(account_sid, auth_token)
        message = client.messages.create(
            from_='whatsapp:+14155238886', # Twilio Sandbox नंबर
            body=message_body,
            to=f'whatsapp:{to_number}'
        )
        return True
    except Exception as e:
        st.error(f"मेसेज पाठवताना एरर आला ({to_number}): {e}")
        return False

st.title("🏥 डॉक्टर अपॉइंटमेंट ॲप")

menu = ["अपॉइंटमेंट बुक करा", "नवीन डॉक्टर ॲड करा", "सर्व अपॉइंटमेंट्स पहा"]
choice = st.sidebar.selectbox("पर्याय निवडा", menu)

# पर्याय १: नवीन डॉक्टर ॲड करणे (नंबरसह)
if choice == "नवीन डॉक्टर ॲड करा":
    st.subheader("नवीन डॉक्टरची नोंदणी")
    doc_name = st.text_input("डॉक्टरांचे नाव (उदा. Dr. XYZ)")
    specialty = st.text_input("स्पेशालिटी (उदा. Skin, Dental)")
    doc_phone = st.text_input("डॉक्टरांचा WhatsApp नंबर (+91 सह, उदा. +919876543210)")
    
    if st.button("डॉक्टर सेव्ह करा"):
        if doc_name and doc_phone:
            c.execute("INSERT INTO doctors (name, specialty, doc_phone) VALUES (?, ?, ?)", 
                      (doc_name, specialty, doc_phone))
            conn.commit()
            st.success(f"{doc_name} यांचे नाव आणि नंबर सेव्ह झाला आहे!")
        else:
            st.warning("कृपया नाव आणि मोबाईल नंबर दोन्ही भरा.")

# पर्याय २: अपॉइंटमेंट बुकिंग (दोघांना मेसेज जाईल)
elif choice == "अपॉइंटमेंट बुक करा":
    st.subheader("अपॉइंटमेंट घ्या")
    
    c.execute("SELECT name, specialty, doc_phone FROM doctors")
    docs = c.fetchall()
    
    if not docs:
        st.warning("आधी 'नवीन डॉक्टर ॲड करा' मध्ये जाऊन डॉक्टरांचे नाव टाका.")
    else:
        # ड्रॉपडाउनसाठी नावांची लिस्ट आणि नंबर मॅपिंग
        doc_options = {f"{d[0]} ({d[1]})": d[2] for d in docs}
        selected_doc_label = st.selectbox("डॉक्टर निवडा", list(doc_options.keys()))
        selected_doc_phone = doc_options[selected_doc_label] # निवडलेल्या डॉक्टरचा नंबर
        
        p_name = st.text_input("तुमचे नाव")
        p_phone = st.text_input("तुमचा WhatsApp नंबर (+91 सह, उदा. +919876543210)")
        app_date = st.date_input("तारीख निवडा", min_value=datetime.date.today())
        app_time = st.time_input("वेळ निवडा")
        followup_days = st.number_input("किती दिवसांनी Follow-up मेसेज हवा?", min_value=1, value=7)
        
        if st.button("अपॉइंटमेंट कन्फर्म करा"):
            if p_name and p_phone:
                followup_date = app_date + datetime.timedelta(days=followup_days)
                c.execute('''INSERT INTO appointments 
                             (patient_name, phone, doctor, app_date, app_time, followup_date, reminder_sent, followup_sent) 
                             VALUES (?, ?, ?, ?, ?, ?, 0, 0)''', 
                          (p_name, p_phone, selected_doc_label, str(app_date), str(app_time), str(followup_date)))
                conn.commit()
                
                # ३. रुग्णाला (Patient) मेसेज पाठवणे
                patient_msg = (f"नमस्कार {p_name}, तुमची {selected_doc_label} सोबतची अपॉइंटमेंट "
                               f"{app_date} रोजी {app_time} वाजता कन्फर्म झाली आहे.")
                p_sent = send_whatsapp(p_phone, patient_msg)
                
                # ४. डॉक्टरला (Doctor) मेसेज पाठवणे
                doctor_msg = (f"नवीन अपॉइंटमेंट अलर्ट! रुग्ण: {p_name} ({p_phone}) यांनी "
                              f"{app_date} रोजी {app_time} वाजता अपॉइंटमेंट बुक केली आहे.")
                d_sent = send_whatsapp(selected_doc_phone, doctor_msg)
                
                if p_sent and d_sent:
                    st.success("अपॉइंटमेंट बुक झाली आणि तुम्हाला व डॉक्टरांना WhatsApp मेसेज पाठवला आहे!")
            else:
                st.warning("कृपया तुमचे नाव आणि नंबर टाका.")

# पर्याय ३: बुकिंग लिस्ट
elif choice == "सर्व अपॉइंटमेंट्स पहा":
    st.subheader("बुक झालेल्या अपॉइंटमेंट्स")
    c.execute("SELECT * FROM appointments")
    data = c.fetchall()
    st.dataframe(data)
