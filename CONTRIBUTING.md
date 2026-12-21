# Contributing to replydebt

Thanks for helping! replydebt is small on purpose: Python 3.10+, no runtime dependencies, no network, and your mail never leaves your computer.

## Setup

```bash
git clone https://github.com/victorbarrera1/replydebt && cd replydebt
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check . && ruff format --check .
```

## Branches (git flow)

- `main` holds released versions only, each one tagged (`v0.1.0`, ...).
- `develop` is where the next version comes together.
- Work on `feature/<short-name>` branches created from `develop`, and open your PR against `develop`.
- Releases go through `release/<version>` and are merged into `main` and back into `develop`.
- Urgent fixes for a release go through `hotfix/<version>` from `main`.

## Commits

Small commits, one topic each, in the form `type(scope): description`, for example `fix(clean): cut Yahoo quote headers`. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.

## What makes a good PR

- A test for every behavior change, with the smallest mailbox that shows it (see `tests/conftest.py`).
- No runtime dependencies, and nothing that needs a network connection or an API key.
- Never send, delete or change mail: replydebt only reads.
- New quote or signature formats come with a sample in `tests/test_clean.py`.
- Update `CHANGELOG.md` under **Unreleased**.

## Reporting a wrong result

Please include what replydebt listed or missed, the output of `replydebt PATH --format json` for that thread, and the headers plus the first lines of the message (anonymize names and addresses).
