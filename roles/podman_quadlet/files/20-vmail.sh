#!/bin/bash
# Runs in the boky/postfix entrypoint via /docker-init.d. Creates the vmail user (uid/gid 1000,
# matching Dovecot's vmail) and installs the Maildir delivery helper used by the vmail pipe transport.
set -e
getent group vmail >/dev/null || groupadd -g 1000 vmail
getent passwd vmail >/dev/null || useradd -u 1000 -g vmail -M -s /usr/sbin/nologin vmail
install -m 0755 /docker-init.d/vmail-deliver /usr/local/bin/vmail-deliver
