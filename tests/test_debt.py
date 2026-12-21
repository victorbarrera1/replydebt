from replydebt.debt import find, guess_me, threads
from replydebt.mail import from_message, read

from .conftest import NOW, make


def mails(path):
    return list(read(path))


def test_threads_join_replies(mbox_path):
    groups = {t.subject: len(t.messages) for t in threads(mails(mbox_path))}
    assert groups["Logo files"] == 2


def test_threads_join_by_subject_without_headers():
    a = from_message(make("a@x.com", "me@x.com", "Budget", "Can you check?", 3, "b1"))
    b = from_message(make("me@x.com", "a@x.com", "RE: Budget", "Done.", 2, "b2"))
    assert len(threads([a, b])) == 1


def test_owed_and_waiting(mbox_path):
    owed, waiting = find(mails(mbox_path), ["vic@acme.com"], now=NOW)
    subjects = [d.thread.subject for d in owed]
    assert subjects == ["Quote for the website", "Q1 numbers"]
    top = owed[0]
    assert top.days == 5 and top.who == "Laura Pérez"
    assert top.asks == ["Can you send the updated quote by Friday?"]
    assert "mentions a deadline" in top.reasons
    assert [d.thread.subject for d in waiting] == ["Contract draft"]
    assert waiting[0].days == 9 and waiting[0].who == "ben@partner.io"


def test_cc_only_when_asked(mbox_path):
    owed, _ = find(mails(mbox_path), ["vic@acme.com"], now=NOW, include_cc=True)
    offsite = next(d for d in owed if d.thread.subject == "Offsite")
    assert "you are only in Cc" in offsite.reasons


def test_min_days(mbox_path):
    owed, _ = find(mails(mbox_path), ["vic@acme.com"], now=NOW, min_days=3)
    assert [d.thread.subject for d in owed] == ["Quote for the website"]


def test_guess_me_from_gmail_labels_or_recipients(mbox_path):
    assert guess_me(mails(mbox_path)) == ["vic@acme.com"]
    sent = from_message(
        make("me@x.com", "a@x.com", "Hi", "x", 1, "s1", headers={"X-Gmail-Labels": "Sent,Opened"})
    )
    assert guess_me([sent]) == ["me@x.com"]


def test_later_reply_in_another_branch_counts():
    q = from_message(make("a@x.com", "me@x.com", "Plan", "Can you approve the plan?", 4, "p1"))
    other = from_message(make("b@x.com", "me@x.com", "Re: Plan", "Me too, approve?", 3, "p2", reply_to="p1"))
    mine = from_message(make("me@x.com", "a@x.com", "Re: Plan", "Approved.", 2, "p3", reply_to="p1"))
    owed, _ = find([q, other, mine], ["me@x.com"], now=NOW)
    assert owed == []
