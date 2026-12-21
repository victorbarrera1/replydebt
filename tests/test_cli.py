import json

from replydebt.cli import main

NOW = "2026-03-20T12:00:00+00:00"


def run(capsys, *args):
    code = main([*args, "--now", NOW])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_text_report(capsys, mbox_path):
    code, out, err = run(capsys, str(mbox_path), "--me", "vic@acme.com")
    assert code == 0
    assert out.startswith("2 emails wait for your reply")
    assert "Laura Pérez" in out and "Can you send the updated quote by Friday?" in out
    assert "no question; maybe just acknowledge it" in out
    assert "1 of your questions have no answer yet" in out and "ben@partner.io" in out


def test_guesses_me_and_says_so(capsys, mbox_path):
    _, _, err = run(capsys, str(mbox_path))
    assert "assuming you are vic@acme.com" in err


def test_json(capsys, mbox_path):
    _, out, _ = run(capsys, str(mbox_path), "--me", "vic@acme.com", "--format", "json")
    data = json.loads(out)
    assert [d["subject"] for d in data["owed"]] == ["Quote for the website", "Q1 numbers"]
    assert data["owed"][0]["days"] == 5 and data["owed"][0]["deadline"] is True
    assert data["waiting"][0]["subject"] == "Contract draft"


def test_markdown(capsys, mbox_path):
    _, out, _ = run(capsys, str(mbox_path), "--me", "vic@acme.com", "--format", "md")
    assert "| 5d | Laura Pérez | Quote for the website | Can you send the updated quote by Friday? |" in out


def test_brief_for_a_chatbot(capsys, mbox_path):
    _, out, _ = run(capsys, str(mbox_path), "--me", "vic@acme.com", "--format", "brief")
    assert out.startswith("I'm catching up on email.")
    assert "## 1. Quote for the website" in out
    assert "> Hi Vic," in out and "Thanks," not in out  # signature removed


def test_waiting_only(capsys, mbox_path):
    _, out, _ = run(capsys, str(mbox_path), "--me", "vic@acme.com", "--waiting")
    assert "Contract draft" in out and "Quote for the website" not in out


def test_cc_and_days(capsys, mbox_path):
    _, out, _ = run(capsys, str(mbox_path), "--me", "vic@acme.com", "--cc", "--days", "2")
    assert "Offsite" in out and "Q1 numbers" not in out


def test_missing_path(capsys):
    assert main(["nope.mbox"]) == 2


def test_empty_folder(capsys, tmp_path):
    assert main([str(tmp_path)]) == 2
    assert "no messages found" in capsys.readouterr().err
