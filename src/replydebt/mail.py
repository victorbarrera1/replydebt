"""Read email from mbox files, Maildir folders, .eml files or folders of messages."""

from __future__ import annotations

import email
import email.policy
import email.utils
import html
import mailbox
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

AUTOMATED_SENDER = re.compile(
    r"(no[-_.]?reply|unsubscribe|do[-_.]?not[-_.]?reply|notifications?@|mailer-daemon|postmaster@|bounce|"
    r"newsletter|news@|info@|alerts?@|updates?@|billing@|support@.*zendesk|calendar-notification)",
    re.I,
)
BULK_BODY = re.compile(
    r"(unsubscribe|darse de baja|desuscrib|view (this|it) in your browser|ver (este correo|en el navegador)|"
    r"this is an automated|automated notification|mensaje autom[aá]tico|do not reply to this|no responda a este|"
    r"you are receiving this|recibes este correo|manage (your )?(email )?preferences|"
    r"(cannot|can't|unable to) (read|view|see) this e-?mail|si no puedes ver este correo|click here to (view|unsubscribe|be removed))",
    re.I,
)
SUBJECT_PREFIX = re.compile(r"^\s*((re|fw|fwd|rv|tr|aw|sv|vs|res|enc|ref)\s*(\[\d+\])?\s*:\s*)+", re.I)


@dataclass
class Mail:
    message_id: str
    subject: str
    sender: str  # address, lowercase
    sender_name: str
    to: list[str]
    cc: list[str]
    date: datetime | None
    body: str
    in_reply_to: str = ""
    references: list[str] = field(default_factory=list)
    automated: bool = False
    labels: list[str] = field(default_factory=list)
    source: str = ""

    @property
    def topic(self) -> str:
        """Subject without Re:/Fwd: prefixes, lowercase, for threading by subject."""
        return " ".join(SUBJECT_PREFIX.sub("", self.subject).lower().split())

    @property
    def recipients(self) -> list[str]:
        return self.to + self.cc


def _addresses(values) -> list[str]:
    pairs = email.utils.getaddresses([str(v) for v in values if v])
    return [addr.lower() for _, addr in pairs if "@" in addr]


def _date(value) -> datetime | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(str(value))
    except (TypeError, ValueError, IndexError):
        return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _text_from_html(markup: str) -> str:
    markup = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", markup)
    markup = re.sub(r"(?is)<blockquote\b.*?</blockquote>", "\n", markup)  # quoted replies
    markup = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>", "\n", markup)
    markup = re.sub(r"<[^>]+>", " ", markup)
    text = html.unescape(markup)
    return "\n".join(" ".join(line.split()) for line in text.splitlines())


def _body(message) -> str:
    plain, rich = None, None
    parts = message.walk() if message.is_multipart() else [message]
    for part in parts:
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        kind = part.get_content_type()
        if kind not in ("text/plain", "text/html"):
            continue
        try:
            content = part.get_content()
        except (LookupError, ValueError, AssertionError):
            payload = part.get_payload(decode=True) or b""
            content = payload.decode("utf-8", errors="replace")
        if kind == "text/plain" and plain is None:
            plain = content
        elif kind == "text/html" and rich is None:
            rich = content
    if plain is not None and plain.strip():
        return plain
    return _text_from_html(rich) if rich else ""


def from_message(message, source: str = "") -> Mail:
    name, address = email.utils.parseaddr(str(message.get("From", "")))
    body = _body(message)
    auto = bool(
        message.get("List-Id")
        or message.get("List-Unsubscribe")
        or str(message.get("Precedence", "")).lower() in ("bulk", "list", "junk")
        or str(message.get("Auto-Submitted", "no")).lower() not in ("", "no")
        or message.get("X-Autoreply")
        or message.get("X-Autorespond")
        or AUTOMATED_SENDER.search(address or "")
        or BULK_BODY.search(body)
    )
    labels = [label.strip() for label in str(message.get("X-Gmail-Labels", "")).split(",") if label.strip()]
    references = re.findall(r"<[^>]+>", str(message.get("References", "")))
    in_reply_to = (re.findall(r"<[^>]+>", str(message.get("In-Reply-To", ""))) or [""])[0]
    subject = " ".join(str(message.get("Subject", "") or "").split())
    return Mail(
        message_id=str(message.get("Message-ID", "") or "").strip(),
        subject=subject,
        sender=(address or "").lower(),
        sender_name=name or (address or "").split("@")[0],
        to=_addresses(message.get_all("To", []) or []),
        cc=_addresses(message.get_all("Cc", []) or []),
        date=_date(message.get("Date")),
        body=body,
        in_reply_to=in_reply_to,
        references=references,
        automated=auto,
        labels=labels,
        source=source,
    )


def _parse_bytes(data: bytes):
    return email.message_from_bytes(data, policy=email.policy.default)


def _looks_like_mail(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            head = handle.read(2048)
    except OSError:
        return False
    return bool(re.search(rb"(?im)^(message-id|from|date|subject|received):", head))


def _is_mbox(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(5) == b"From "
    except OSError:
        return False


def read(path: str | Path) -> Iterator[Mail]:
    """Every message under a path: an mbox, a Maildir, a .eml, or a folder of any of those."""
    path = Path(path)
    if path.is_file():
        if _is_mbox(path):
            box = mailbox.mbox(str(path), factory=None, create=False)
            for key in box.keys():
                yield from_message(_parse_bytes(box.get_bytes(key)), f"{path}#{key}")
        elif _looks_like_mail(path):
            yield from_message(_parse_bytes(path.read_bytes()), str(path))
        return
    if (path / "cur").is_dir() and (path / "new").is_dir():
        box = mailbox.Maildir(str(path), factory=None, create=False)
        for key in box.keys():
            yield from_message(_parse_bytes(box.get_bytes(key)), f"{path}#{key}")
        for sub in sorted(p for p in path.iterdir() if p.is_dir() and p.name.startswith(".")):
            yield from read(sub)
        return
    for child in sorted(path.rglob("*")):
        if child.is_file() and not any(
            part in ("cur", "new", "tmp") for part in child.relative_to(path).parts[:-1]
        ):
            yield from read(child)
        elif child.is_dir() and (child / "cur").is_dir() and (child / "new").is_dir():
            yield from read(child)
