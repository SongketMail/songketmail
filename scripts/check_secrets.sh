#!/usr/bin/env bash
# Secret, Token, Password, and Private Key Scanner for SongketMail
# Usage: ./scripts/check_secrets.sh
set -euo pipefail

echo "Scanning tracked files for secrets, tokens, hardcoded passwords, and private keys..."

FOUND=0

# 1. Check for private key / certificate headers
if git grep -nE -- "-----BEGIN (RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----" -- ':!scripts/check_secrets.sh'; then
  echo "ERROR: Private key material detected in tracked files!"
  FOUND=1
fi

# 2. Check for common cloud / API / Git tokens
if git grep -nE -- "(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]+)" -- ':!scripts/check_secrets.sh'; then
  echo "ERROR: API token or cloud credential detected in tracked files!"
  FOUND=1
fi

# 3. Check for tracked .env or private cert/key files
TRACKED_SENSITIVE=$(git ls-files | grep -E '(\.env$|\.pem$|\.key$|\.p12$|\.pfx$|id_rsa$|id_ed25519$)' || true)
if [[ -n "$TRACKED_SENSITIVE" ]]; then
  echo "ERROR: Sensitive file(s) tracked in Git:"
  echo "$TRACKED_SENSITIVE"
  FOUND=1
fi

# 4. Check for hardcoded passwords/secret keys in Ansible vars, roles, and playbooks
#    (permits empty "", Jinja2 {{ ... }} lookups, and podman secret references)
HARDCODED_PASS=$(git grep -nEi -- '(password|passwd|secret_key|db_pass)[[:space:]]*[:=][[:space:]]*["'\'']?[^"'\''[:space:]#]+' \
  -- group_vars/ roles/ playbooks/ \
  | grep -vE '\{\{|""|'\'''\''|type=env|target=|Secret=|podman secret|name:|msg:|#|use_grant_password' || true)
if [[ -n "$HARDCODED_PASS" ]]; then
  echo "ERROR: Hardcoded password or secret key detected in Ansible/Quadlet files:"
  echo "$HARDCODED_PASS"
  FOUND=1
fi

if [[ "$FOUND" -ne 0 ]]; then
  echo "Secret scan FAILED. Remove sensitive data before pushing."
  exit 1
fi

echo "Secret scan PASSED: No credentials, tokens, hardcoded passwords, or private keys found in tracked files."
