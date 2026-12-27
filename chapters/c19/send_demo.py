from pathlib import Path

from pulse.report_delivery import SmtpSettings, build_email, send_email

cfg = SmtpSettings()  # values come from PULSE_SMTP_* environment variables
version = Path("reports/archive/2025-03/v001")
msg = build_email(version, cfg.sender, cfg.recipients)
send_email(msg, cfg)
print(f"sent {len(msg.as_bytes()):,} bytes to {cfg.recipients} via {cfg.host}")
