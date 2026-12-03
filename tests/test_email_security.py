"""
tests/test_email_security.py - Unit test suite for Part 25 Email Security & JMAP Protocol.

Verifies OKF v0.1 frontmatter standards, email security design specifications,
Ansible group_vars security-by-default parameters, and Quadlet container template settings.
"""

import os

DOCS_DIR = "docs"
GROUP_VARS_FILE = "group_vars/all.yml"
QUADLET_DIR = "roles/podman_quadlet/templates"


def _read_file(path: str) -> str:
    """Reads and returns the string content of the target file path.

    Args:
        path (str): File path relative to repository root.

    Returns:
        str: UTF-8 string contents of the file.
    """
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_email_security_docs_exist():
    """Verifies that Markdown and HTML documentation for Part 25 exists."""
    md_path = os.path.join(DOCS_DIR, "email-security-design.md")
    html_path = os.path.join(DOCS_DIR, "email-security-design.html")
    assert os.path.isfile(md_path), "email-security-design.md missing"
    assert os.path.isfile(html_path), "email-security-design.html missing"


def test_email_security_okf_frontmatter():
    """Verifies OKF v0.1 frontmatter header in email-security-design.md."""
    content = _read_file(os.path.join(DOCS_DIR, "email-security-design.md"))
    assert content.startswith("---")
    parts = content.split("---")
    assert len(parts) >= 3
    frontmatter = parts[1]
    assert 'okf_version: "0.2"' in frontmatter
    assert "type: documentation" in frontmatter
    assert "Email Security" in frontmatter
    assert "dane" in frontmatter
    assert "jmap" in frontmatter


def test_email_security_markdown_contents():
    """Verifies critical security concepts in email-security-design.md."""
    content = _read_file(os.path.join(DOCS_DIR, "email-security-design.md"))

    # Core transport & encryption requirements
    assert "from the wire to the mailbox" in content
    assert "Security is a default, not an add-on" in content
    assert "DANE" in content
    assert "MTA-STS" in content
    assert "TLS Reporting" in content or "TLSRPT" in content
    assert "ACMEv2" in content
    assert "Smallstep" in content or "step-ca" in content
    assert "S/MIME" in content
    assert "OpenPGP" in content
    assert "JMAP" in content
    assert "JSON Meta Application Protocol" in content
    assert "RFC 8620" in content
    assert "RFC 8621" in content
    assert "Rust" in content
    assert "Independently Security-Audited" in content or "independently security-audited" in content.lower()


def test_email_security_html_structure():
    """Verifies HTML structure and heading anchors for email-security-design.html."""
    content = _read_file(os.path.join(DOCS_DIR, "email-security-design.html"))
    assert 'id="1-executive-summary-security-philosophy"' in content
    assert 'id="3-strong-transport-security-dane-mta-sts-tls-reporting"' in content
    assert 'id="4-automatic-tls-provisioning-via-acmev2-smallstep-ca"' in content
    assert 'id="5-zero-trust-mailbox-encryption-at-rest-openpgp-smime"' in content
    assert 'id="6-json-meta-application-protocol-jmap-rfc-8620-rfc-8621"' in content
    assert 'id="8-ansible-security-by-default-playbook-mapping"' in content


def test_group_vars_security_controls():
    """Verifies security-by-default configuration parameters in group_vars/all.yml."""
    content = _read_file(GROUP_VARS_FILE)
    assert "enable_dane: true" in content
    assert "enable_mta_sts: true" in content
    assert "enable_tls_rpt: true" in content
    assert "enable_acme_v2: true" in content
    assert "ca.songketmail.internal" in content
    assert "enable_openpgp_smime_at_rest: true" in content
    assert "enable_jmap_protocol: true" in content
    assert "jmap_port: 8443" in content
    assert "dkim_rotation_days: 90" in content
    assert "- smallstep" in content


def test_smallstep_quadlet_template():
    """Verifies smallstep.container Quadlet template definition."""
    path = os.path.join(QUADLET_DIR, "smallstep.container")
    assert os.path.isfile(path)
    content = _read_file(path)
    assert "[Container]" in content
    assert "smallstep/step-ca" in content
    pod_tpl = _read_file(os.path.join(QUADLET_DIR, "skm_service_pod.pod"))
    assert "NetworkAlias=ca.songketmail.internal" in pod_tpl
    assert "Environment=DOCKER_STEPCA_INIT_ACME=true" in content
    assert "/home/step/certs:Z" in content
    assert "/home/step/secrets:Z" in content
    assert "PublishPort=9000:9000" in pod_tpl
    assert "Pod={{ cluster_prefix }}_smallstep.pod" in content


def test_proxy_quadlet_security_env_vars():
    """Verifies ACMEv2, Smallstep CA and JMAP route settings in proxy.container."""
    proxy = _read_file(os.path.join(QUADLET_DIR, "proxy.container"))
    pod_tpl = _read_file(os.path.join(QUADLET_DIR, "skm_service_pod.pod"))
    assert "PublishPort=8443:8443" in pod_tpl
    assert "Environment=USE_ACME=yes" in proxy
    assert "Environment=ACME_DIRECTORY_URL={{ smallstep_ca_url }}/acme/acme/directory" in proxy
    assert "Environment=ACME_CA_CERT_PATH=/etc/ssl/smallstep-certs/root_ca.crt" in proxy
    assert "Environment=jmap.songketmail.internal_USE_REVERSE_PROXY=yes" in proxy
    assert "Environment=DNS_RESOLVERS=" in proxy
    assert "Environment=auth.songketmail.internal_USE_REVERSE_PROXY=yes" in proxy


def test_keycloak_and_dovecot_oauth2_sso_templates():
    """Verifies PostgreSQL-backed Keycloak Quadlet, Dovecot OAuth2/XOAUTH2, and Roundcube SSO configs."""
    kc = _read_file(os.path.join(QUADLET_DIR, "keycloak.container"))
    assert "quay.io/keycloak/keycloak:" in kc
    assert "Environment=KC_DB=postgres" in kc
    assert "Secret={{ cluster_prefix }}_keycloak_db_password,type=env,target=KC_DB_PASSWORD" in kc
    assert "Secret={{ cluster_prefix }}_keycloak_admin_password,type=env,target=KC_BOOTSTRAP_ADMIN_PASSWORD" in kc
    assert "Environment=KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true" in kc

    dc_conf = _read_file(os.path.join(QUADLET_DIR, "dovecot.conf.j2"))
    assert "xoauth2" in dc_conf and "oauthbearer" in dc_conf
    assert "driver = oauth2" in dc_conf
    assert "/etc/dovecot/dovecot-oauth2.conf.ext" in dc_conf

    dc_oauth = _read_file(os.path.join(QUADLET_DIR, "dovecot-oauth2.conf.ext.j2"))
    assert "introspection_mode = auth" in dc_oauth
    assert "/protocol/openid-connect/token/introspect" in dc_oauth
    assert "username_attribute = email" in dc_oauth

    rc_oauth = _read_file(os.path.join(QUADLET_DIR, "roundcube-oauth.inc.php.j2"))
    assert "$config['oauth_provider'] = 'generic';" in rc_oauth
    assert "$config['oauth_auth_type'] = 'XOAUTH2';" in rc_oauth

    web = _read_file(os.path.join(QUADLET_DIR, "web.container"))
    assert "Secret={{ cluster_prefix }}_keycloak_roundcube_secret,type=env,target=ROUNDCUBEMAIL_OAUTH_CLIENT_SECRET" in web


def test_shutdown_non_ops_podman_playbook_guards_control_plane():
    pb = _read_file(os.path.join("playbooks", "shutdown_non_ops_podman.yml"))
    for protected in [
        "skm-ops-postgres",
        "skm-gitea",
        "skm-semaphore",
        "skm-ara",
        "skm_ops_postgres.service",
        "skm_ops_gitea.service",
        "skm_ops_semaphore.service",
        "skm_ops_ara.service",
    ]:
        assert protected in pb, f"Shutdown playbook must protect {protected}"

    assert "ansible.builtin.systemd_service" in pb
    assert "not (is_limited_environment | default(false) | bool)" in pb
    assert pb.index("- proxy") < pb.index("- keycloak") < pb.index("- db")

    gitops = _read_file(os.path.join("playbooks", "bootstrap_gitops.yml"))
    assert "Shutdown Non-Ops Podman Services" in gitops
    assert "playbooks/shutdown_non_ops_podman.yml" in gitops
    assert "SongketMail Local Host (SSH)" in gitops
