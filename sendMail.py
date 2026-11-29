import smtplib
import ssl
from email.message import EmailMessage

DEFAULT_SMTP_PORT = 465  # implicit TLS (SMTP_SSL)
TIMEOUT_SECONDS = 30


def sendmail(smtp, content, url):
    msg = EmailMessage()
    msg["Subject"] = smtp["message"]
    msg["From"] = smtp["senderEmail"]
    msg["To"] = smtp["receiverEmail"]
    msg.set_content("{}\n\nURL: {}".format(content, url))

    port = int(smtp.get("port", DEFAULT_SMTP_PORT))
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(smtp["endpoint"], port, context=context, timeout=TIMEOUT_SECONDS) as server:
        server.login(smtp["senderEmail"], smtp["password"])
        server.send_message(msg)

    print("sent mail")
