#!/usr/bin/env python3
"""Forward Google Calendar invitations from a Maildir.

Usage: gcal_forward.py MAILDIR FROM TO

Each message in MAILDIR/new whose Sender is Google Calendar is sent to TO,
from FROM, through msmtp (using the msmtp account whose "from" is FROM), and
then moved to MAILDIR/cur (still unread), so it is never sent twice. Each
forwarded message is reported with one line holding its subject.
"""

import email.policy
import email.utils
import os
import subprocess
import sys
from email.parser import BytesParser

SENDERS = {"calendar-notification@google.com",
           "noreply-calendar-sync@google.com"}

if len(sys.argv) != 4:
    sys.exit(__doc__)
maildir, from_addr, to_addr = sys.argv[1:]

for name in os.listdir(os.path.join(maildir, "new")):
    path = os.path.join(maildir, "new", name)
    with open(path, "rb") as f:
        msg = BytesParser(policy=email.policy.default).parse(f)
    if email.utils.parseaddr(msg.get("Sender", ""))[1].lower() not in SENDERS:
        continue

    # Keep the content (text, HTML, invitation), so the recipient can RSVP;
    # replace the headers of the original delivery.
    subject = msg.get("Subject", "")
    for header in set(msg.keys()):
        if not header.lower().startswith(("content-", "mime-version")):
            del msg[header]
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = "Fwd: " + subject
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = email.utils.make_msgid(
        domain=from_addr.partition("@")[2])
    subprocess.run(["msmtp", "-t", "-f", from_addr], input=msg.as_bytes(),
                   check=True)

    # In cur/, a Maildir file name needs the ":2,<flags>" suffix; with no
    # flags the message stays unread. mbsync already adds it in new/ too.
    if ":2," not in name:
        name += ":2,"
    os.rename(path, os.path.join(maildir, "cur", name))
    print("forwarded:", subject)
