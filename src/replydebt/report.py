"""Show the debts as a terminal list, Markdown, JSON or a brief to paste into a chatbot."""

from __future__ import annotations

import json
import os
import sys

from replydebt.clean import reply_text
from replydebt.debt import Debt


def use_color(stream=sys.stdout) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(stream, "isatty") and stream.isatty()


def paint(text: str, code: str, color: bool) -> str:
    return f"\033[{code}m{text}\033[0m" if color else text


def age(days: int | None) -> str:
    if days is None:
        return "?"
    if days == 0:
        return "today"
    if days < 60:
        return f"{days}d"
    return f"{days // 30}mo"


def _cut(text: str, size: int) -> str:
    return text if len(text) <= size else text[: size - 1].rstrip() + "…"


def text(owed: list[Debt], waiting: list[Debt], color: bool = False, limit: int = 20) -> str:
    lines: list[str] = []
    if owed:
        lines.append(paint(f"{len(owed)} emails wait for your reply", "1", color))
    else:
        lines.append(paint("Nothing waits for your reply. Inbox zero, in spirit.", "1;32", color))
    for i, debt in enumerate(owed[:limit], start=1):
        days_color = "31" if (debt.days or 0) >= 7 else "33" if (debt.days or 0) >= 2 else "32"
        when = paint(f"{age(debt.days):>5}", days_color, color)
        who = paint(_cut(debt.who, 22).ljust(22), "36", color)
        lines.append(f"{i:>3}. {when}  {who}  {_cut(debt.thread.subject, 60)}")
        for ask in debt.asks[:2]:
            lines.append(f"            {paint('?', '33', color)} {_cut(ask, 100)}")
        if not debt.asks:
            lines.append(f"            {paint('no question; maybe just acknowledge it', '90', color)}")
    if len(owed) > limit:
        lines.append(paint(f"     … and {len(owed) - limit} more (use --limit)", "90", color))
    if waiting:
        lines.append("")
        lines.append(paint(f"{len(waiting)} of your questions have no answer yet", "1", color))
        for debt in waiting[: min(limit, 5)]:
            when = paint(f"{age(debt.days):>5}", "90", color)
            who = paint(_cut(debt.who, 22).ljust(22), "36", color)
            lines.append(f"     {when}  {who}  {_cut(debt.thread.subject, 60)}")
        if len(waiting) > 5:
            lines.append(paint(f"     … and {len(waiting) - 5} more (use --waiting)", "90", color))
    return "\n".join(lines) + "\n"


def markdown(owed: list[Debt], waiting: list[Debt], limit: int = 50) -> str:
    out = [
        "# Emails waiting for your reply",
        "",
        "| Waiting | From | Subject | What they asked |",
        "|---|---|---|---|",
    ]
    for debt in owed[:limit]:
        ask = "<br>".join(a.replace("|", "\\|") for a in debt.asks[:2]) or "—"
        subject = debt.thread.subject.replace("|", "\\|")
        out.append(f"| {age(debt.days)} | {debt.who} | {subject} | {ask} |")
    if waiting:
        out += [
            "",
            "## Your questions without an answer",
            "",
            "| Waiting | To | Subject | You asked |",
            "|---|---|---|---|",
        ]
        for debt in waiting[:limit]:
            ask = "<br>".join(a.replace("|", "\\|") for a in debt.asks[:2])
            subject = debt.thread.subject.replace("|", "\\|")
            out.append(f"| {age(debt.days)} | {debt.who} | {subject} | {ask} |")
    return "\n".join(out) + "\n"


def _debt_json(debt: Debt) -> dict:
    last = debt.thread.last
    return {
        "subject": debt.thread.subject,
        "who": debt.who,
        "from": last.sender,
        "waiting_since": debt.waiting_since.isoformat() if debt.waiting_since else None,
        "days": debt.days,
        "asks": debt.asks,
        "deadline": debt.deadline,
        "direct": debt.direct,
        "score": debt.score,
        "reasons": debt.reasons,
        "message_id": last.message_id,
        "source": last.source,
    }


def as_json(owed: list[Debt], waiting: list[Debt]) -> str:
    data = {"owed": [_debt_json(d) for d in owed], "waiting": [_debt_json(d) for d in waiting]}
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


BRIEF_INTRO = """I'm catching up on email. Below are {count} threads where someone is waiting for my reply,
most urgent first. For each one, write a short reply draft I can paste:

- Answer what they asked. If you need a fact only I know, write [?] and what is missing.
- Same language as their email, my usual tone, no greeting longer than one word.
- If a thread only needs an acknowledgement, say so in one line.
- At the end, list anything I should do today, not just answer.
"""


def brief(owed: list[Debt], me: list[str], limit: int = 10, chars: int = 1200) -> str:
    chosen = owed[:limit]
    out = [BRIEF_INTRO.format(count=len(chosen)).rstrip(), ""]
    mine = {a.lower() for a in me}
    for i, debt in enumerate(chosen, start=1):
        out.append(f"## {i}. {debt.thread.subject}")
        waiting = f"waiting {debt.days} days" if debt.days is not None else "waiting"
        out.append(f"From {debt.who} <{debt.thread.last.sender}>, {waiting}.")
        if debt.asks:
            out.append("They asked: " + " / ".join(debt.asks))
        out.append("")
        for mail in debt.thread.messages[-3:]:
            who = "Me" if mail.sender in mine else (mail.sender_name or mail.sender)
            when = mail.date.strftime("%Y-%m-%d") if mail.date else "?"
            body = _cut(reply_text(mail.body).strip(), chars) or "(no text)"
            out.append(f"**{who}** ({when}):")
            out.append("> " + body.replace("\n", "\n> "))
            out.append("")
    return "\n".join(out).rstrip() + "\n"
