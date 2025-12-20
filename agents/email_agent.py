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

    def format_as_html(self, text):
        """Converts basic Markdown to HTML."""
        import re
        html = text
        # Headers ## -> <h3>
        html = re.sub(r'#{2,}\s+(.*)', r'<h3>\1</h3>', html)
        # Bold **text** -> <b>text</b>
        html = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', html)
        # Lists * item -> <li>item</li> (Simple bullet)
        html = re.sub(r'^\*\s+(.*)', r'<li>\1</li>', html, flags=re.MULTILINE)
        # Newlines -> <br>
        html = html.replace('\n', '<br>')
        return html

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
            
            raw_report = report_data.get('investigation', {}).get('investigation_report', 'No details available.')
            formatted_report = self.format_as_html(raw_report)

            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                    h3 {{ color: #2c3e50; border-bottom: 2px solid #eee; padding-bottom: 5px; }}
                    li {{ margin-bottom: 5px; }}
                    b {{ color: #333; }}
                    .report-container {{ background-color: #f9f9f9; padding: 20px; border-radius: 5px; border: 1px solid #ddd; }}
                </style>
            </head>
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
                <div class="report-container">
                    {formatted_report}
                </div>
                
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
