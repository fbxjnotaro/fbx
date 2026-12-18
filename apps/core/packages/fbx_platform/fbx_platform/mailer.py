"""Outgoing e-mail, console only: each message is printed and kept in `outbox` until a delivery backend lands."""

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    body: str


outbox: deque[Email] = deque(maxlen=100)


def send_email(to: str, subject: str, body: str) -> None:
    outbox.append(Email(to=to, subject=subject, body=body))
    print(f"[mail] to={to} subject={subject!r}\n{body}", flush=True)
