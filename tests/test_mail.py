from replydebt.mail import from_message, read

from .conftest import make


def test_reads_mbox(mbox_path):
    mails = list(read(mbox_path))
    assert len(mails) == 7
    first = mails[0]
    assert first.sender == "laura@client.cl" and first.sender_name == "Laura Pérez"
    assert first.to == ["vic@acme.com"]
    assert first.topic == "quote for the website"


def test_reads_maildir_and_eml_folder(maildir_path, eml_dir):
    assert len(list(read(maildir_path))) == 7
    assert len(list(read(eml_dir))) == 7  # notes.txt is not a message


def test_automated_mail_is_flagged(mbox_path):
    mails = {m.subject: m for m in read(mbox_path)}
    assert mails["50% off!"].automated
    assert not mails["Quote for the website"].automated


def test_html_only_body_is_turned_into_text():
    msg = make("a@x.com", "b@x.com", "Hi", "", 0, "h1")
    msg.clear_content()
    msg.set_content("<p>Can you call me?</p><blockquote>old stuff</blockquote>", subtype="html")
    mail = from_message(msg)
    assert "Can you call me?" in mail.body and "old stuff" not in mail.body


def test_reply_headers_and_subject_prefixes():
    msg = make("a@x.com", "b@x.com", "RE: Fwd: RV: Budget", "ok", 0, "r2", reply_to="r1")
    mail = from_message(msg)
    assert mail.topic == "budget"
    assert mail.in_reply_to == "<r1@example.com>" and mail.references == ["<r1@example.com>"]
