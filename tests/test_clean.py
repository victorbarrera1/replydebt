from replydebt.clean import asks, has_deadline, reply_text


def test_gmail_quote_removed():
    body = "Sounds good, see you then.\n\nOn Tue, Mar 3, 2026 at 10:00 Ana <ana@x.com> wrote:\n> Lunch?\n"
    assert reply_text(body) == "Sounds good, see you then."


def test_outlook_header_block_removed_but_from_in_text_kept():
    body = "Approved.\n\nFrom: Ana Rojas\nSent: Monday\nTo: Vic\nSubject: budget\n\nold text"
    assert reply_text(body) == "Approved."
    assert reply_text("From: the client side, all good.") == "From: the client side, all good."


def test_spanish_quote_and_signature():
    body = "Te confirmo el jueves.\n\nSaludos,\nPedro\nEnviado desde mi iPhone\n\nEl lun, 2 mar 2026, Vic escribió:\n> ¿Puedes el jueves?"
    assert reply_text(body) == "Te confirmo el jueves."


def test_legal_footer_removed():
    body = "Please call me.\n\nCONFIDENTIALITY NOTICE: This e-mail is intended only for..."
    assert reply_text(body) == "Please call me."


def test_inline_quotes_skipped_reply_below_kept():
    body = "> Can you do Friday?\nYes, Friday works.\n> And the venue?\nThe usual one."
    assert reply_text(body) == "Yes, Friday works.\nThe usual one."


def test_asks_questions_and_requests():
    text = (
        "Hi Vic,\n\nWe got the draft. Can you send the updated\nquote by Friday?\nAlso please check the logo."
    )
    assert asks(text) == ["Can you send the updated quote by Friday?", "Also please check the logo."]


def test_attachments_and_fyi_are_not_asks():
    assert asks("Phillip, please see the attached report.") == []
    assert asks("FYI, the numbers are in the folder.") == []


def test_spanish_asks():
    assert asks("Hola Pedro: ¿me confirmas la reunión?\nPor favor envíame el contrato.") == [
        "¿me confirmas la reunión?",
        "Por favor envíame el contrato.",
    ]


def test_deadline():
    assert has_deadline("Need it by Friday")
    assert has_deadline("lo necesito para mañana")
    assert not has_deadline("No rush at all")
