"""Diagrams for the Security topic (modules/11-security.yaml)."""
from svg import Diagram, TONES, flow, stack, table


def fig_secret_leak():
    d, _ = flow("When a secret leaks: order matters", [
        ("1. Revoke", "rotate the key now:\nassume it's copied", "red"), ("2. Check", "provider logs:\nwas it used?", "amber"),
        ("3. Clean up", "code, then Git\nhistory", "blue"), ("4. Prevent", "gitleaks in CI,\npush protection", "green")],
        note="Deleting the file is NOT enough: the secret stays in every old commit and every clone.")
    return d


def fig_hash_vs_encrypt():
    return table("Encoding, hashing, encryption: three different things", ["", "Reversible?", "Used for", "Example"], [
        ["Encoding", "yes, by anyone", "safe transport of bytes", "base64 (k8s Secrets!)"],
        ["Hashing", "no: one way", "checking files, storing passwords", "sha256sum, bcrypt"],
        ["Encryption", "yes, with the key", "keeping data secret", "TLS, age, Sealed Secrets"],
        ["Signing", "anyone can check", "proving who made it", "SSH keys, cosign"]],
        widths=[140, 170, 230, 180], tones=["red", "amber", "green", "blue"])


def fig_defense_depth():
    return stack("Defense in depth: every layer assumes the one outside it has failed", [
        ("Network", "firewall, only the tunnel is public, NetworkPolicies", "blue"),
        ("Identity", "SSH keys only, no passwords, short-lived tokens", "purple"),
        ("Least privilege", "RBAC: each account can do only its job", "teal"),
        ("Workload", "non-root containers, read-only filesystem, no extra capabilities", "amber"),
        ("Data", "encrypted secrets and backups, tested restores", "green"),
    ], note="An attacker has to beat every layer; you only need one of them to hold.")
