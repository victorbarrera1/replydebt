"""Build examples/inbox/inbox.mbox: a small, made-up mailbox to try replydebt on.

Usage: python examples/inbox/make_mbox.py
"""

from __future__ import annotations

import mailbox
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)
ME = "Sam Rivera <sam@northwind.dev>"

MAILS = [
    # (from, to, subject, body, days ago, id, in reply to, cc, extra headers)
    (
        "Laura Pérez <laura@clientco.cl>",
        ME,
        "Presupuesto sitio web",
        "Hola Sam:\n\n¿Me puedes enviar el presupuesto actualizado antes del viernes? Lo necesito para el directorio.\n\nSaludos,\nLaura",
        6,
        "m1",
        None,
        None,
        {},
    ),
    (
        "Ben Cole <ben@partner.io>",
        ME,
        "API keys for staging",
        "Hey Sam,\n\nCould you share the staging API keys with Priya? She starts on Monday.\nThanks!\nBen",
        3,
        "m2",
        None,
        None,
        {},
    ),
    (
        "Ana Ortiz <ana@northwind.dev>",
        ME,
        "Logo files",
        "Do you have the SVG version of the logo?",
        4,
        "m3",
        None,
        None,
        {},
    ),
    (
        ME,
        "Ana Ortiz <ana@northwind.dev>",
        "Re: Logo files",
        "Sure, attached.\n\nOn Wed, Ana Ortiz wrote:\n> Do you have the SVG version of the logo?",
        4,
        "m4",
        "m3",
        None,
        {},
    ),
    (
        "Tom Reed <tom@northwind.dev>",
        ME,
        "Q4 numbers",
        "FYI, the Q4 numbers are in the shared folder.",
        1,
        "m5",
        None,
        None,
        {},
    ),
    (
        "Deals <news@shopmail.com>",
        ME,
        "50% off everything!",
        "Big sale this week. Unsubscribe here.",
        1,
        "m6",
        None,
        None,
        {"List-Unsubscribe": "<mailto:x@shopmail.com>"},
    ),
    (
        ME,
        "Marta Díaz <marta@legalpartners.cl>",
        "Contrato de servicios",
        "Hola Marta:\n\n¿Pudiste revisar la cláusula de confidencialidad? Te la envié el martes.\n\nGracias,\nSam",
        9,
        "m7",
        None,
        None,
        {},
    ),
    (
        "Carla Diaz <carla@northwind.dev>",
        "Dan Park <dan@northwind.dev>",
        "Offsite room",
        "Dan, can you book the room for Thursday?",
        2,
        "m8",
        None,
        ME,
        {},
    ),
    (
        "Jordan Lee <jordan@agency.co>",
        ME,
        "Re: Launch video",
        "Hi Sam, quick one: are you OK with the 30-second cut, or do you want the long version for the launch?\n\nOn Mon, Sam wrote:\n> Looks great so far",
        12,
        "m9",
        "m0",
        None,
        {},
    ),
    (ME, "Jordan Lee <jordan@agency.co>", "Launch video", "Looks great so far", 14, "m0", None, None, {}),
    (
        "GitHub <noreply@github.com>",
        ME,
        "[northwind/app] PR #42 merged",
        "Merged by dan.",
        0,
        "m10",
        None,
        None,
        {},
    ),
]


def main() -> None:
    target = HERE / "inbox.mbox"
    target.unlink(missing_ok=True)
    box = mailbox.mbox(str(target))
    for sender, to, subject, body, days, mid, reply, cc, headers in MAILS:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = sender, to, subject
        if cc:
            msg["Cc"] = cc
        msg["Date"] = format_datetime(NOW - timedelta(days=days, hours=days % 5))
        msg["Message-ID"] = f"<{mid}@example.com>"
        if reply:
            msg["In-Reply-To"] = msg["References"] = f"<{reply}@example.com>"
        for key, value in headers.items():
            msg[key] = value
        msg.set_content(body)
        box.add(msg)
    box.flush()
    box.close()
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
