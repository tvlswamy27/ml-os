import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class EmailService:
    def __init__(self):
        self.host = os.environ.get("SMTP_HOST")
        self.port = int(os.environ.get("SMTP_PORT", "587"))
        self.user = os.environ.get("SMTP_USER")
        self.password = os.environ.get("SMTP_PASS")
        self.use_tls = os.environ.get("SMTP_TLS", "true").lower() == "true"

    def send_password_reset(self, to_email: str, reset_link: str) -> bool:
        subject = "Reset your PrismPath Password"
        body = f"""
        Hello,
        
        You requested to reset your PrismPath password.
        Click the link below to set a new password:
        
        {reset_link}
        
        If you did not request this, please ignore this email.
        """
        
        if not self.host:
            # Fallback for development
            print("\n" + "="*50)
            print(" DEVELOPMENT EMAIL FALLBACK ")
            print("="*50)
            print(f"To: {to_email}")
            print(f"Subject: {subject}")
            print("Body:")
            print(body)
            print("="*50 + "\n")
            return True

        msg = MIMEMultipart()
        msg['From'] = self.user or "noreply@mlos.org"
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        try:
            with smtplib.SMTP(self.host, self.port) as server:
                if self.use_tls:
                    server.starttls()
                if self.user and self.password:
                    server.login(self.user, self.password)
                server.send_message(msg)
            return True
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False
