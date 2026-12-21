# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-21

### Added

- Readers for mbox (Gmail Takeout, Thunderbird, Apple Mail), Maildir, `.eml` files and folders of messages.
- Threads from `References` and `In-Reply-To`, joined by subject and people when those headers are missing.
- Emails waiting for your reply, ranked by questions, deadlines, direct mail, known senders and age, and your own questions nobody answered.
- Removal of quoted replies, signatures and legal footers in English and Spanish, and detection of questions and requests.
- Reports as a terminal list, Markdown, JSON and a brief to paste into a chatbot for reply drafts.
- Newsletters, notifications and mailing lists are skipped.
