import time
import sqlite3
import datetime
# येथे send_whatsapp फंक्शन इम्पोर्ट करा

conn = sqlite3.connect('clinic.db')
c = conn.cursor()

while True:
    now = datetime.datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    
    # १. १० मिनिटे आधीचा Reminder तपासणे
    c.execute("SELECT id, patient_name, phone, app_date, app_time FROM appointments WHERE reminder_sent = 0")
    for row in c.fetchall():
        app_id, name, phone, a_date, a_time = row
        app_datetime = datetime.datetime.strptime(f"{a_date} {a_time}", "%Y-%m-%d %H:%M:%S")
        
        # जर अपॉइंटमेंटला १० मिनिटे किंवा त्यापेक्षा कमी वेळ राहिला असेल
        diff = (app_datetime - now).total_seconds() / 60
        if 0 < diff <= 10:
            msg = f"रिमाइंडर {name}: तुमच्या अपॉइंटमेंटला फक्त १० मिनिटे राहिली आहेत, लवकर हॉस्पिटलला पोहोचा!"
            # send_whatsapp(phone, msg)
            c.execute("UPDATE appointments SET reminder_sent = 1 WHERE id = ?", (app_id,))
            conn.commit()

    # २. Follow-up मेसेज तपासणे (सकाळी १० वाजता)
    if now.hour == 10 and now.minute == 0:
        c.execute("SELECT id, patient_name, phone, doctor FROM appointments WHERE followup_date = ? AND followup_sent = 0", (today_str,))
        for row in c.fetchall():
            app_id, name, phone, doc = row
            msg = f"नमस्कार {name}, आज तुमचा {doc} यांच्याकडे Follow-up आहे. कृपया वेळेत तपासणी करून घ्या."
            # send_whatsapp(phone, msg)
            c.execute("UPDATE appointments SET followup_sent = 1 WHERE id = ?", (app_id,))
            conn.commit()

    time.sleep(60) # दर १ मिनिटाने पुन्हा तपासेल
