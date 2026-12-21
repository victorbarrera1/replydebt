"""Command line interface: replydebt PATH... [options]."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from replydebt import __version__, report
from replydebt.debt import find, guess_me
from replydebt.mail import read


def _date(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"not a date: {value} (use YYYY-MM-DD)") from error
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="replydebt",
        description="Find the emails waiting for your reply in an mbox, Maildir or folder of .eml files.",
    )
    parser.add_argument("paths", nargs="+", help="mbox file, Maildir folder, .eml file or folder of messages")
    parser.add_argument("--me", action="append", help="your email address (repeatable); guessed if missing")
    parser.add_argument("--format", choices=["text", "md", "json", "brief"], default="text")
    parser.add_argument("--days", type=int, default=0, help="only threads waiting at least this many days")
    parser.add_argument("--cc", action="store_true", help="also count threads where you were only in Cc")
    parser.add_argument("--waiting", action="store_true", help="list only your questions nobody answered")
    parser.add_argument("--limit", type=int, default=20, help="how many to show (default 20, brief: 10)")
    parser.add_argument("--now", type=_date, help="pretend today is this date (for old archives)")
    parser.add_argument("--version", action="version", version=f"replydebt {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    mails = []
    for path in args.paths:
        try:
            mails.extend(read(path))
        except FileNotFoundError:
            print(f"replydebt: {path}: not found", file=sys.stderr)
            return 2
    if not mails:
        print("replydebt: no messages found", file=sys.stderr)
        return 2
    me = [a.lower() for a in (args.me or guess_me(mails))]
    if not args.me:
        print(f"replydebt: assuming you are {', '.join(me) or '?'} (set it with --me)", file=sys.stderr)
    now = args.now
    if now is None:
        newest = max((m.date for m in mails if m.date), default=None)
        now = datetime.now(timezone.utc)
        if newest and (now - newest).days > 60:
            print(
                f"replydebt: newest message is from {newest:%Y-%m-%d}; ages are counted from today (use --now)",
                file=sys.stderr,
            )
    owed, waiting = find(mails, me, now=now, include_cc=args.cc, min_days=args.days)
    if args.waiting:
        owed = []
    try:
        if args.format == "json":
            sys.stdout.write(report.as_json(owed, waiting))
        elif args.format == "md":
            sys.stdout.write(report.markdown(owed, waiting, limit=args.limit))
        elif args.format == "brief":
            limit = args.limit if "--limit" in (argv or sys.argv) else 10
            sys.stdout.write(report.brief(waiting if args.waiting else owed, me, limit=limit))
        else:
            if args.waiting:
                sys.stdout.write(
                    report.text([], waiting, color=report.use_color(), limit=args.limit).split("\n", 1)[1]
                )
            else:
                sys.stdout.write(report.text(owed, waiting, color=report.use_color(), limit=args.limit))
    except BrokenPipeError:
        return 0
    return 0
