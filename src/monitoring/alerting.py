"""Gmail SMTP alerting for pipeline notifications."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, List, Optional

import aiosmtplib

from src.config import settings
from src.monitoring.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Alert:
    title: str
    message: str
    severity: str = "info"
    timestamp: datetime = None
    success: bool = True
    details: Optional[Dict] = None


class AlertManager:
    def __init__(self):
        self.gmail_address = settings.gmail_address
        self.gmail_password = settings.gmail_app_password
        self.alert_email = settings.alert_email
        self._smtp_host = "smtp.gmail.com"
        self._smtp_port = 587
        self._alerts: List[Alert] = []

    async def send_alert(
        self,
        title: str,
        message: str,
        success: bool = True,
        severity: str = "info",
        details: Optional[Dict] = None,
    ) -> bool:
        if not self.gmail_address or not self.gmail_password:
            logger.warning("Gmail credentials not configured, skipping alert")
            return False

        alert = Alert(
            title=title,
            message=message,
            severity=severity,
            timestamp=datetime.utcnow(),
            success=success,
            details=details,
        )

        try:
            await self._send_email(alert)
            self._alerts.append(alert)
            logger.info(f"Alert sent: {title}")
            return True
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
            return False

    async def send_batch_alerts(self, alerts: List[Alert]) -> int:
        sent = 0
        for alert in alerts:
            if await self.send_alert(
                alert.title,
                alert.message,
                alert.success,
                alert.severity,
                alert.details,
            ):
                sent += 1
        return sent

    async def _send_email(self, alert: Alert):
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[Market Data] {alert.title}"
        msg["From"] = self.gmail_address
        msg["To"] = self.alert_email

        html_content = self._create_html_content(alert)
        text_content = self._create_text_content(alert)

        part1 = MIMEText(text_content, "plain")
        part2 = MIMEText(html_content, "html")
        msg.attach(part1)
        msg.attach(part2)

        await aiosmtplib.send(
            msg,
            hostname=self._smtp_host,
            port=self._smtp_port,
            username=self.gmail_address,
            password=self.gmail_password,
            use_tls=True,
        )

    def _create_html_content(self, alert: Alert) -> str:
        status_color = "green" if alert.success else "red"
        status_text = "SUCCESS" if alert.success else "FAILURE"

        details_html = ""
        if alert.details:
            details_html = "<h3>Details</h3><ul>"
            for key, value in alert.details.items():
                details_html += f"<li><strong>{key}:</strong> {value}</li>"
            details_html += "</ul>"

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #1a73e8; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f9f9f9; }}
                .status {{ display: inline-block; padding: 5px 15px; background-color: {status_color}; color: white; border-radius: 4px; }}
                .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Market Data Pipeline Alert</h1>
                </div>
                <div class="content">
                    <p><span class="status">{status_text}</span></p>
                    <h2>{alert.title}</h2>
                    <p>{alert.message.replace(chr(10), '<br>')}</p>
                    {details_html}
                    <p><em>Timestamp: {alert.timestamp.isoformat()}</em></p>
                </div>
                <div class="footer">
                    <p>This is an automated alert from the Market Data Pipeline</p>
                </div>
            </div>
        </body>
        </html>
        """

    def _create_text_content(self, alert: Alert) -> str:
        status_text = "SUCCESS" if alert.success else "FAILURE"

        details_text = ""
        if alert.details:
            details_text = "\nDetails:\n"
            for key, value in alert.details.items():
                details_text += f"  {key}: {value}\n"

        return f"""
Market Data Pipeline Alert
===========================

Status: {status_text}
Title: {alert.title}
Timestamp: {alert.timestamp.isoformat()}

Message:
{alert.message}
{details_text}

---
This is an automated alert.
        """

    def get_recent_alerts(self, limit: int = 10) -> List[Alert]:
        return self._alerts[-limit:]

    def clear_alerts(self):
        self._alerts.clear()


async def create_alert_manager() -> AlertManager:
    return AlertManager()
