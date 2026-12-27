from pathlib import Path

from pulse.report_delivery import build_email

msg = build_email(
    Path("reports/archive/2025-03/v001"),
    sender="Pulse Reports <reports@pulselabs.example>",
    recipients=["ops@pulselabs.example", "director@pulselabs.example"],
)
print(msg["Subject"], "|", msg.get_content_type())
for part in msg.iter_parts():
    size = len(part.get_payload(decode=True))
    print(f"  {part.get_filename() or '(text body)':<22} {size:>8,} bytes")
print(msg.get_body(("plain",)).get_content())
