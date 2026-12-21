"""Build small mailboxes on the fly, so no binary fixtures are needed."""

from __future__ import annotations

import mailbox
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime

import pytest

NOW = datetime(2026, 3, 20, 12, 0, tzinfo=timezone.utc)


def make(
    sender: str,
    to: str,
    subject: str,
    body: str,
    days_ago: float,
    msgid: str,
    reply_to: str | None = None,
    cc: str | None = None,
    headers: dict | None = None,
    html: str | None = None,
) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    msg["Date"] = format_datetime(NOW - timedelta(days=days_ago))
    msg["Message-ID"] = f"<{msgid}@example.com>"
    if reply_to:
        msg["In-Reply-To"] = f"<{reply_to}@example.com>"
        msg["References"] = f"<{reply_to}@example.com>"
    for key, value in (headers or {}).items():
        msg[key] = value
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype="html")
    return msg


def inbox() -> list[EmailMessage]:
    me = "Vic <vic@acme.com>"
    return [
        # 1. Client asks a question, no reply yet -> owed
        make(
            "Laura Pérez <laura@client.cl>",
            me,
            "Quote for the website",
            "Hi Vic,\n\nCan you send the updated quote by Friday?\nWe need it for the board.\n\nThanks,\nLaura",
            5,
            "q1",
        ),
        # 2. Ana asked, you replied -> not owed
        make("Ana <ana@acme.com>", me, "Logo files", "Do you have the SVG of the logo?", 4, "l1"),
        make(
            me,
            "Ana <ana@acme.com>",
            "Re: Logo files",
            "Sure, attached.\n\nOn Tue, Ana wrote:\n> Do you have the SVG?",
            3,
            "l2",
            "l1",
        ),
        # 3. Newsletter -> ignored
        make(
            "Deals <news@shop.com>",
            me,
            "50% off!",
            "Big sale. Unsubscribe here.",
            1,
            "n1",
            headers={"List-Unsubscribe": "<mailto:x@shop.com>"},
        ),
        # 4. You asked Ben, he never answered -> waiting on them
        make(
            me,
            "Ben <ben@partner.io>",
            "Contract draft",
            "Ben, could you review the contract and let me know?",
            9,
            "c1",
        ),
        # 5. You are only in Cc -> skipped unless --cc
        make(
            "Carla <carla@acme.com>",
            "Dan <dan@acme.com>",
            "Offsite",
            "Dan, can you book the room?",
            2,
            "o1",
            cc=me,
        ),
        # 6. FYI with no question, sent to you -> owed but low priority
        make(
            "Tom <tom@acme.com>", me, "Q1 numbers", "FYI, the Q1 numbers are in the shared folder.", 1, "f1"
        ),
    ]


@pytest.fixture
def mbox_path(tmp_path):
    path = tmp_path / "all.mbox"
    box = mailbox.mbox(str(path))
    for msg in inbox():
        box.add(msg)
    box.flush()
    box.close()
    return path


@pytest.fixture
def maildir_path(tmp_path):
    path = tmp_path / "Mail"
    box = mailbox.Maildir(str(path))
    for msg in inbox():
        box.add(msg)
    box.close()
    return path


@pytest.fixture
def eml_dir(tmp_path):
    folder = tmp_path / "emls"
    folder.mkdir()
    for i, msg in enumerate(inbox()):
        (folder / f"{i}.eml").write_bytes(bytes(msg))
    (folder / "notes.txt").write_text("not an email")
    return folder
