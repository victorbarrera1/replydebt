"""Keep only what the sender wrote: no quoted replies, no signature, no legal footer."""

from __future__ import annotations

import re

# Lines that start the quoted part of a reply, in the formats of common mail apps.
QUOTE_HEADERS = [
    re.compile(r"^\s*On .{4,120}(wrote|escribió|a écrit|schrieb)\s*:?\s*$", re.I),
    re.compile(r"^\s*El .{4,120}escribió\s*:?\s*$", re.I),
    re.compile(
        r"^\s*-{2,}\s*(Original Message|Mensaje original|Forwarded message|Mensaje reenviado)\s*-{2,}", re.I
    ),
    re.compile(r"^\s*_{10,}\s*$"),  # Outlook separator
    re.compile(r"^\s*(From|De|Von)\s*:\s*.+$", re.I),  # Outlook header block; checked with Sent/Enviado below
    re.compile(r"^\s*Begin forwarded message\s*:?", re.I),
    re.compile(r"^\s*-{5,}\s*Forwarded by", re.I),  # Lotus Notes
]
OUTLOOK_SENT = re.compile(r"^\s*(Sent|Enviado|Date|Fecha|Gesendet)\s*:", re.I)
SIGNATURE_START = [
    re.compile(r"^--\s*$"),
    re.compile(r"^\s*[*=_]{10,}\s*$"),  # banner lines that open disclaimers
    re.compile(r"^\s*(Sent from my|Enviado desde mi|Get Outlook for|Obtener Outlook para)\b", re.I),
    re.compile(
        r"^\s*(CONFIDENTIALITY|This (e-?mail|message) (and any|is intended|contains)|AVISO DE CONFIDENCIALIDAD|Este (correo|mensaje) (es|y sus|contiene))",
        re.I,
    ),
]
CLOSINGS = re.compile(
    r"^\s*(thanks|thank you|many thanks|best|best regards|regards|kind regards|cheers|saludos|"
    r"un saludo|atentamente|gracias|muchas gracias|abrazos?|slds|bye)\s*[,.!]?\s*$",
    re.I,
)


def reply_text(body: str) -> str:
    """The new part of a message, without quotes and signature."""
    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    kept: list[str] = []
    for i, line in enumerate(lines):
        if line.lstrip().startswith(">"):
            # inline quotes: skip them, keep reading in case the reply is below
            continue
        header = next((p for p in QUOTE_HEADERS if p.match(line)), None)
        if header is not None:
            if header.pattern.startswith(r"^\s*(From|De|Von)"):
                window = lines[i + 1 : i + 5]
                if not any(OUTLOOK_SENT.match(w) for w in window):
                    kept.append(line)
                    continue
            break
        if any(p.match(line) for p in SIGNATURE_START):
            break
        kept.append(line)
    # drop a closing like "Thanks,\nAna" and what follows when it is near the end
    for i in range(len(kept) - 1, max(-1, len(kept) - 8), -1):
        if CLOSINGS.match(kept[i]):
            kept = kept[:i]
            break
    text = "\n".join(kept).strip()
    return re.sub(r"\n{3,}", "\n\n", text)


SENTENCE = re.compile(r"(?<=[.!?])\s+|\n{2,}")
REQUEST = re.compile(
    r"\b(can you|could you|would you|will you|can we|could we|please|pls|let me know|lmk|any update|"
    r"what do you think|thoughts\?|do you (have|know|want|need)|are you (able|available|ok)|is it (ok|possible)|"
    r"waiting (for|on) your|need your|your (input|approval|feedback|answer|confirmation|sign.?off)|"
    r"puedes|podrías|podrias|puede usted|podría|podria|me avisas|me confirmas|confirmame|confírmame|"
    r"por favor|favor de|quedo atent|espero tu|necesito (que|tu)|qué te parece|que te parece|tienes)\b",
    re.I,
)
NOT_AN_ASK = re.compile(
    r"\b(please (find|see) (the )?(attached|enclosed|below)|enclosed please find|attached (please find|is|are)|"
    r"(let me know|feel free to (contact|reach out|call)( me)?|do not hesitate to contact( me)?) if you have any (questions|comments)|"
    r"if you have any (questions|comments)|si tienes (alguna )?duda|cualquier duda|"
    r"please note|please be advised|please (excuse|forgive)|disculpa|perd[oó]n|adjunto (te )?env[ií]o|te adjunto|se adjunta)\b",
    re.I,
)
SALUTATION = re.compile(
    r"^(?:(?i:hi|hello|hey|dear|hola|estimad[oa]s?|buen(?:os|as) d[ií]as)\s+)?"
    r"(?!(?i:please|thanks|also|so|ok|okay|yes|no|well|now|then|por|gracias|bueno|ademas|además)\b)"
    r"[A-ZÁÉÍÓÚÑ][\w.'-]{1,20}\s*(?:,|:|--|-)\s+"
)
DEADLINE = re.compile(
    r"\b(today|tonight|tomorrow|asap|urgent|eod|end of (the )?(day|week)|by (monday|tuesday|wednesday|thursday|"
    r"friday|saturday|sunday|noon|tomorrow|\d)|hoy|mañana|manana|urgente|antes del?|a más tardar|cuanto antes)\b",
    re.I,
)


def asks(text: str, limit: int = 3) -> list[str]:
    """Questions and requests in the new part of a message."""
    found: list[str] = []
    # lines wrapped at 72 columns are one sentence; bullets and blank lines are not
    text = re.sub(r"\n(?!\s*([-*•]|\d+[.)])\s)(?=\S)", " ", text)
    for sentence in SENTENCE.split(text):
        sentence = " ".join(sentence.split())
        sentence = re.sub(r"^(\[image\]\s*)+|^<<[^>]*>>\s*", "", sentence, flags=re.I)
        sentence = SALUTATION.sub("", sentence)
        # mail clients that lost their encoding turn spaces into "?": "format.? I did"
        sentence = re.sub(r"(?<=[.!,;:])\?+|\s+\?+(?=\s|$)|\?{2,}", "", sentence).strip()
        if len(sentence) < 6 or len(sentence) > 400:
            continue
        if NOT_AN_ASK.search(sentence) and not sentence.endswith("?"):
            continue
        if sentence.endswith("?") or REQUEST.search(sentence):
            if sentence not in found:
                found.append(sentence)
        if len(found) >= limit:
            break
    return found


def has_deadline(text: str) -> bool:
    return bool(DEADLINE.search(text))
