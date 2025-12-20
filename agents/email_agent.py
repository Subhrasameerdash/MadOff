import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
import logging
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("EmailAgent")

class EmailAgent:
    def __init__(self):
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.sender_email = os.getenv("EMAIL_USER")
        self.sender_password = os.getenv("EMAIL_PASSWORD")

    def send_report(self, recipient_email, report_data):
        """
        Sends the investigation report to the recipient.
        """
        if not self.sender_email or not self.sender_password:
            logger.warning("Email credentials not set. Skipping email.")
            return {"status": "Skipped", "reason": "No credentials"}

        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = recipient_email
            msg['Subject'] = f"BikeShield Investigation Report - {report_data.get('input_file', 'Claim')}"

            # Format HTML Body
            verdict = report_data.get('investigation', {}).get('final_recommendation', 'REVIEW')
            payable = report_data.get('payout', {}).get('summary', {}).get('final_payable_amount', 0)
            
            html_body = f"""
            <html>
            <body>
                <h2>🛡️ BikeShield Investigation Report</h2>
                <p>Hello,</p>
                <p>Your claim has been processed by our AI Adjudicator.</p>
                
                <h3>Summary</h3>
                <ul>
                    <li><strong>Verdict:</strong> {verdict}</li>
                    <li><strong>Final Payable:</strong> ₹{payable}</li>
                    <li><strong>File:</strong> {report_data.get('input_file')}</li>
                </ul>

                <h3>Full Report</h3>
                <pre style="background-color: #f4f4f4; padding: 10px;">
{report_data.get('investigation', {}).get('investigation_report', 'No details available.')}
                </pre>
                
                <p>Regards,<br>BikeShield AI Team</p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))

            # Send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
                
            logger.info(f"Email sent successfully to {recipient_email}")
            return {"status": "Success"}

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return {"status": "Failed", "error": str(e)}

if __name__ == "__main__":
    # Test
    agent = EmailAgent()
    if agent.sender_email:
        print("Email Agent Configured.")
    else:
        print("Email Agent Missing Credentials.")
