#!/bin/bash
# Installed by Ansible into /docker-init.d (a directory mount). Runs during the
# boky/postfix entrypoint, after its own sed on /etc/postfix/master.cf.
# Copies the rendered master.cf (with the smtps 465 wrappermode listener) in place.
# Do not bind-mount master.cf directly: the entrypoint's sed -i fails on it.
set -e
cp /docker-init.d/master.cf /etc/postfix/master.cf
