"""
Notification Service — mock email/Slack alert dispatcher.
Production swap:
  Email  → smtplib / SendGrid / AWS SES
  Slack  → slack_sdk WebClient
  SMS    → Twilio
"""

from config import now
from data.mock_data import EMPLOYEES, NOTIFICATION_LOG, next_notification_id, resolve_employee
from data.store import save_record

VALID_CHANNELS = {"email", "slack", "sms"}


def send_notification(
    recipient_id: str,
    message:      str,
    channel:      str = "slack",
    subject:      str = "",
    priority:     str = "normal",
) -> dict:
    """
    Sends a notification to an employee via the specified channel.
    Logs the notification and returns a confirmation.
    """
    channel = channel.lower()
    if channel not in VALID_CHANNELS:
        return {"error": f"Invalid channel '{channel}'. Must be one of: {sorted(VALID_CHANNELS)}"}

    recipient_id, problem = resolve_employee(recipient_id)
    if problem:
        return {"error": problem}

    emp    = EMPLOYEES[recipient_id]
    notif_id = next_notification_id()
    created_at    = now()

    record = {
        "id":           notif_id,
        "recipient_id": recipient_id,
        "recipient":    emp["name"],
        "channel":      channel,
        "subject":      subject or "Enterprise Assistant Notification",
        "message":      message,
        "priority":     priority,
        "sent_at":      created_at,
        "status":       "sent",
        "destination":  emp["email"] if channel == "email" else f"@{emp['name'].split()[0].lower()}",
    }
    NOTIFICATION_LOG.append(record)
    save_record("notification", record)

    channel_label = {"email": f"email ({emp['email']})", "slack": f"Slack (@{emp['name'].split()[0].lower()})", "sms": "SMS"}.get(channel, channel)
    return {
        "notification_id": notif_id,
        "recipient":       emp["name"],
        "channel":         channel,
        "destination":     record["destination"],
        "sent_at":         created_at,
        "message":         f"Notification sent to {emp['name']} via {channel_label}.",
    }


def get_notification_log(recipient_id: str | None = None, limit: int = 20) -> dict:
    """Returns the notification history, optionally filtered by recipient."""
    logs = list(NOTIFICATION_LOG)
    if recipient_id:
        logs = [n for n in logs if n["recipient_id"] == recipient_id]
    logs = sorted(logs, key=lambda x: x["sent_at"], reverse=True)[:limit]
    return {"count": len(logs), "notifications": logs}
