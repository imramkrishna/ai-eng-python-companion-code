"""Archive built reports as immutable versions and email them."""

import argparse
import json
import mimetypes
import shutil
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

mimetypes.add_type(
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx"
)


def archive(build_dir: Path, root: Path) -> Path | None:
    """Copy a build into root/<period>/vNNN; return None if the data is unchanged."""
    manifest = json.loads((build_dir / "manifest.json").read_text())
    period_dir = root / manifest["period"]
    period_dir.mkdir(parents=True, exist_ok=True)
    versions = sorted(period_dir.glob("v[0-9][0-9][0-9]"))
    if versions:
        latest = json.loads((versions[-1] / "manifest.json").read_text())
        if latest["data_fingerprint"] == manifest["data_fingerprint"]:
            return None  # same input data: re-running is a no-op
    target = period_dir / f"v{len(versions) + 1:03d}"
    staging = period_dir / f".staging-{target.name}"
    shutil.rmtree(staging, ignore_errors=True)  # leftovers of a crashed run
    shutil.copytree(build_dir, staging)
    staging.rename(target)  # atomic on one filesystem: readers never see half
    (period_dir / "LATEST").write_text(target.name + "\n")
    return target


class SmtpSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PULSE_SMTP_")
    host: str = "localhost"
    port: int = 587
    username: str | None = None
    password: SecretStr | None = None
    starttls: bool = True
    sender: str = "Pulse Reports <reports@pulselabs.example>"
    recipients: list[str] = []


def build_email(version_dir: Path, sender: str, recipients: list[str]) -> EmailMessage:
    manifest = json.loads((version_dir / "manifest.json").read_text())
    msg = EmailMessage()
    msg["Subject"] = f"Pulse air-quality report {manifest['period']}"
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    bullets = "\n".join(f"- {line}" for line in manifest["highlights"])
    msg.set_content(
        f"Highlights for {manifest['period']}:\n\n{bullets}\n\n"
        f"Full report attached (version {version_dir.name})."
    )
    for kind in ("pdf", "xlsx"):
        path = version_dir / manifest["files"][kind]["name"]
        ctype, _ = mimetypes.guess_type(path.name)
        maintype, subtype = (ctype or "application/octet-stream").split("/")
        msg.add_attachment(
            path.read_bytes(), maintype=maintype, subtype=subtype, filename=path.name
        )
    return msg


def send_email(msg: EmailMessage, cfg: SmtpSettings) -> None:
    with smtplib.SMTP(cfg.host, cfg.port, timeout=30) as smtp:
        if cfg.starttls:
            smtp.starttls(context=ssl.create_default_context())
        if cfg.username and cfg.password:
            smtp.login(cfg.username, cfg.password.get_secret_value())
        smtp.send_message(msg)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pulse-send-report")
    parser.add_argument("--period", required=True, help="YYYY-MM")
    parser.add_argument("--archive", type=Path, default=Path("reports/archive"))
    args = parser.parse_args(argv)
    period_dir = args.archive / args.period
    version_dir = period_dir / (period_dir / "LATEST").read_text().strip()
    cfg = SmtpSettings()
    send_email(build_email(version_dir, cfg.sender, cfg.recipients), cfg)
    print(f"sent {version_dir} to {len(cfg.recipients)} recipient(s)")


if __name__ == "__main__":
    main()
