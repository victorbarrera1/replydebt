# replydebt

**Find the emails that are waiting for your reply, and get them drafted.** replydebt reads your mailbox export (Gmail Takeout, Thunderbird, Apple Mail, any mbox, Maildir or `.eml` folder), lists who asked you what and how long ago, and turns the list into a brief you can paste into ChatGPT, Claude or any chatbot to get reply drafts. Everything runs on your computer.

![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![license](https://img.shields.io/badge/license-MIT-green)

![replydebt listing the emails that wait for a reply and building a brief for a chatbot](docs/demo.gif)

```bash
pipx install git+https://github.com/victorbarrera1/replydebt
```

## Why

An inbox shows what is *unread*. What matters is what is *unanswered*: the client who asked for a quote on Tuesday, the colleague who needs a yes before Friday, the question you asked a partner nine days ago that nobody answered. Those hide between newsletters and notifications, and AI assistants can't help with them unless you dig them out and paste them in one by one.

replydebt does the digging. It never sends anything and never connects to your account: it reads a file you exported, so it works with any provider and keeps your mail on your machine.

## What you get

```
4 emails wait for your reply
  1.   11d  Jordan Lee              Launch video
            ? are you OK with the 30-second cut, or do you want the long version for the launch?
  2.    5d  Laura Pérez             Presupuesto sitio web
            ? ¿Me puedes enviar el presupuesto actualizado antes del viernes?
  3.    2d  Ben Cole                API keys for staging
            ? Could you share the staging API keys with Priya?
  4. today  Tom Reed                Q4 numbers
            no question; maybe just acknowledge it

1 of your questions have no answer yet
        8d  marta@legalpartners.cl  Contrato de servicios
```

- **Owed**: threads where someone else wrote last, you are in *To* and you have not answered, ranked by whether they asked something, mention a deadline ("by Friday", "mañana"), wrote to you directly, are people you write to, and how long they have waited.
- **What they asked**: the questions and requests in their last message, with quoted replies, signatures and legal footers removed.
- **Waiting on others**: your own questions that nobody answered, freshest first, so you know whom to nudge.
- **Skipped**: newsletters, notifications and mailing lists (`List-Unsubscribe`, `noreply`, "view in browser"...), threads you already answered in any branch, and mail where you are only in *Cc* (add `--cc` to include it).

## Get reply drafts from a chatbot

```bash
replydebt inbox.mbox --format brief | pbcopy
```

The brief lists the most urgent threads (10 by default) with the last messages of each, cleaned, and a short instruction: answer what they asked, in their language, and mark with `[?]` any fact only you know. Paste it into the assistant you already use and you get one draft per email.

## Export your mail

| Where your mail is | What to give replydebt |
|---|---|
| Gmail | [Google Takeout](https://takeout.google.com/) → Mail → the `.mbox` file. replydebt reads your address from the *Sent* label. |
| Thunderbird | the profile's `Mail/` or `ImapMail/` folder (mbox files), or export with ImportExportTools NG |
| Apple Mail | Mailbox → Export Mailbox… (a folder with an `mbox` file) |
| Outlook | save the messages as `.eml` (or use a converter for `.pst`) and pass the folder |
| Fastmail, mutt, notmuch, isync | the Maildir folder |

You can pass several paths at once, for example your inbox and your sent folder.

## Options

| Option | What it does |
|---|---|
| `--me you@example.com` | Your address (repeatable for aliases). If missing, replydebt guesses it and tells you. |
| `--format text\|md\|json\|brief` | Terminal list (default), Markdown table, JSON for scripts, or the chatbot brief |
| `--days 3` | Only threads waiting at least this many days |
| `--cc` | Also count threads where you were only in Cc |
| `--waiting` | Only your questions that nobody answered |
| `--limit 20` | How many to show (the brief uses 10 unless you set it) |
| `--now 2026-12-21` | Count ages from this date, for old archives |

## How it works

1. Messages are read with Python's standard `mailbox` and `email` modules (mbox, Maildir, `.eml`), with HTML-only mail turned into text.
2. Threads are built from `References` and `In-Reply-To`, and joined by subject and people when an old client dropped those headers.
3. The last human message of each thread decides who owes whom. Your own later reply anywhere in the thread clears it.
4. The new part of each message is kept: Gmail and Outlook quote headers, `>` quotes, signatures, "Sent from my iPhone" and confidentiality notices are cut, in English and Spanish.
5. Questions and requests are sentences ending in `?` or with phrases like "can you", "please", "let me know", "¿puedes", "me confirmas", "por favor"; "please see attached" and "let me know if you have any questions" do not count.

## Limits

- It reads exports, not your live account. Run it on a fresh export.
- Ranking is a heuristic. A one-line "ok?" from your boss can rank below a long request from a vendor.
- Detection of questions works best in English and Spanish.
- Threads where you were in *Bcc* are skipped, because the mail does not show it.

## Tested with

- Generated mailboxes in mbox, Maildir and `.eml` form in the test suite, and the made-up `examples/inbox` mailbox.
- Real mail: about 870 messages of one person from the public [Enron email corpus](https://www.cs.cmu.edu/~enron/) (inbox, sent mail and discussion threads). It surfaced real pending asks ("Have you found the title policy?", a contract amendment to sign and return) and skipped the newsletters and spam, after the fixes that test led to. The data is not included in this repo.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The most useful bug reports are a mail that was wrongly listed or missed, with the headers and the first lines of its body (anonymized).

## License

[MIT](LICENSE)
