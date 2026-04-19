import smtplib
from email.message import EmailMessage

# for smtp server
email = "testemail5960@gmail.com"
password = "password here" #TODO: get this from the env variable.


def password_reset(email_address, verification_id, email_msg):
    msg = EmailMessage()
    msg["Subject"] = "Reset your password"
    msg["From"] = email
    msg["To"] = email_address
    msg.set_content(email_msg)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(email, password)
        smtp.send_message(msg)
