"""Group messages into threads and find the ones that wait on you (or on others)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone

from replydebt.clean import asks, has_deadline, reply_text
from replydebt.mail import Mail


@dataclass
class Thread:
    messages: list[Mail]

    @property
    def last(self) -> Mail:
        return self.messages[-1]

    @property
    def subject(self) -> str:
        return next((m.subject for m in self.messages if m.topic), "(no subject)")


@dataclass
class Debt:
    thread: Thread
    waiting_since: datetime | None
    days: int | None
    asks: list[str]
    direct: bool  # you were in To, not only Cc
    deadline: bool
    known_sender: bool  # you have written to this person before
    score: float
    who: str = ""
    reasons: list[str] = field(default_factory=list)


def _root(mail: Mail, by_id: dict[str, Mail]) -> str:
    if mail.references:
        return mail.references[0]
    seen = set()
    current = mail
    while current.in_reply_to and current.in_reply_to in by_id and current.in_reply_to not in seen:
        seen.add(current.in_reply_to)
        current = by_id[current.in_reply_to]
    return current.in_reply_to or current.message_id or f"subject:{current.topic}"


def threads(mails: list[Mail]) -> list[Thread]:
    """Thread by References / In-Reply-To, then join threads that share a subject and people."""
    by_id = {m.message_id: m for m in mails if m.message_id}
    groups: dict[str, list[Mail]] = {}
    for mail in mails:
        groups.setdefault(_root(mail, by_id), []).append(mail)
    # old clients (and Enron-era Outlook) send replies without headers: join by subject + people
    merged: dict[tuple[str, frozenset[str]], list[Mail]] = {}
    out: list[list[Mail]] = []
    for group in groups.values():
        topic = group[0].topic
        people = frozenset({m.sender for m in group} | {r for m in group for r in m.recipients})
        if not topic or len(topic) < 4:
            out.append(group)
            continue
        for (other_topic, other_people), target in merged.items():
            if other_topic == topic and people & other_people:
                target.extend(group)
                break
        else:
            merged[(topic, people)] = group
            out.append(group)
    epoch = datetime.min.replace(tzinfo=timezone.utc)
    result = []
    for group in out:
        unique = {(m.message_id or id(m)): m for m in group}.values()
        result.append(Thread(sorted(unique, key=lambda m: m.date or epoch)))
    return result


def guess_me(mails: list[Mail]) -> list[str]:
    """Your addresses: senders of Gmail 'Sent' messages, else the most common recipient."""
    sent = Counter(
        m.sender for m in mails if any(label.lower() in ("sent", "enviados") for label in m.labels)
    )
    if sent:
        return [sent.most_common(1)[0][0]]
    received = Counter(r for m in mails if not m.automated for r in m.to)
    return [received.most_common(1)[0][0]] if received else []


def _days(since: datetime | None, now: datetime) -> int | None:
    if since is None:
        return None
    return max(0, (now - since).days)


def find(
    mails: list[Mail],
    me: list[str],
    now: datetime | None = None,
    include_cc: bool = False,
    min_days: int = 0,
) -> tuple[list[Debt], list[Debt]]:
    """Return (you owe a reply, others owe you a reply), most urgent first."""
    now = now or datetime.now(timezone.utc)
    mine = {a.lower() for a in me}
    wrote_to: Counter[str] = Counter(r for m in mails if m.sender in mine for r in m.recipients)
    owed, waiting = [], []
    for thread in threads(mails):
        human = [m for m in thread.messages if not m.automated]
        if not human:
            continue
        last = human[-1]
        if last.date and last.date > now:
            continue
        if last.sender in mine:
            # you wrote last: does it ask something and nobody answered?
            text = reply_text(last.body)
            questions = asks(text)
            others = [r for r in last.to if r not in mine]
            if questions and others:
                days = _days(last.date, now)
                if days is None or days >= max(min_days, 1):
                    waiting.append(
                        Debt(
                            thread=thread,
                            waiting_since=last.date,
                            days=days,
                            asks=questions,
                            direct=True,
                            deadline=has_deadline(text),
                            known_sender=True,
                            score=float(days or 0),
                            who=", ".join(others[:3]),
                        )
                    )
            continue
        in_to = any(r in mine for r in last.to)
        in_cc = any(r in mine for r in last.cc)
        if not in_to and not (include_cc and in_cc):
            continue
        # you replied later in another branch of the thread? then it's not owed
        if any(m.sender in mine and m.date and last.date and m.date >= last.date for m in thread.messages):
            continue
        text = reply_text(last.body)
        questions = asks(text)
        days = _days(last.date, now)
        if days is not None and days < min_days:
            continue
        known = wrote_to[last.sender] > 0
        deadline = has_deadline(text)
        direct = in_to and len(last.to) <= 3
        score = (
            (3.0 if questions else 0.0)
            + (2.0 if deadline else 0.0)
            + (1.5 if direct else 0.0)
            + (1.0 if known else 0.0)
            + (1.0 if any(m.sender in mine for m in thread.messages) else 0.0)
            + min((days or 0) / 7, 3.0)
            - (4.0 if (days or 0) > 90 else 0.0)  # after three months it is probably settled elsewhere
        )
        reasons = []
        if questions:
            reasons.append("asks you something")
        if deadline:
            reasons.append("mentions a deadline")
        if direct:
            reasons.append("sent to you directly")
        elif in_cc and not in_to:
            reasons.append("you are only in Cc")
        if known:
            reasons.append("you have written to them before")
        if (days or 0) > 90:
            reasons.append("older than 3 months")
        owed.append(
            Debt(
                thread=thread,
                waiting_since=last.date,
                days=days,
                asks=questions,
                direct=direct,
                deadline=deadline,
                known_sender=known,
                score=round(score, 2),
                who=last.sender_name or last.sender,
                reasons=reasons,
            )
        )
    owed.sort(key=lambda d: (-d.score, -(d.days or 0)))
    waiting.sort(key=lambda d: d.days or 0)  # the freshest unanswered questions matter most
    return owed, waiting
