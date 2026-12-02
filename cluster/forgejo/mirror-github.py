#!/usr/bin/env python3
"""Adds every GitHub repo of g39832 to Forgejo as a pull mirror (refreshed every 8 hours).
Repos already there are skipped, so it is safe to run again (e.g. after making a new repo).

On the Pi 5:
  python3 ~/Portfolio/cluster/forgejo/mirror-github.py            public repos only
  python3 ~/Portfolio/cluster/forgejo/mirror-github.py --private  also private ones: asks for a
        GitHub token (fine-grained, "All repositories", Contents: Read-only). It is stored inside
        Forgejo's mirror settings so it can keep pulling, and never printed.
"""
import base64, getpass, json, subprocess, sys, urllib.error, urllib.request

GH_USER = "g39832"
FORGEJO = "http://127.0.0.1:30330/api/v1"      # the NodePort; any node's port reaches the mini PC
OWNER = "grayson"


def secret(key):
    out = subprocess.check_output(["kubectl", "-n", "forgejo", "get", "secret", "forgejo-admin",
                                   "-o", "jsonpath={.data.%s}" % key])
    return base64.b64decode(out).decode()


def call(url, token=None, data=None, auth="token"):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 method="POST" if data else "GET")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"{auth} {token}")
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def github_repos(gh_token):
    repos, page = [], 1
    while True:
        if gh_token:
            url = f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}"
        else:
            url = f"https://api.github.com/users/{GH_USER}/repos?per_page=100&page={page}"
        batch = call(url, gh_token, auth="Bearer")
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def main():
    gh_token = None
    if "--private" in sys.argv:
        gh_token = getpass.getpass("GitHub token (read-only, input hidden): ").strip()
    fj_token = secret("api-token")
    added = skipped = failed = 0
    for repo in sorted(github_repos(gh_token), key=lambda r: r["name"].lower()):
        name = repo["name"]
        try:
            call(f"{FORGEJO}/repos/{OWNER}/{name}", fj_token)
            skipped += 1
            continue
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        body = {"clone_addr": repo["clone_url"], "repo_name": name, "repo_owner": OWNER,
                "mirror": True, "mirror_interval": "8h", "private": True, "service": "git",
                "description": (repo.get("description") or "")[:255]}
        if repo["private"]:
            body.update(auth_username=GH_USER, auth_password=gh_token)
        try:
            call(f"{FORGEJO}/repos/migrate", fj_token, body)
            print(f"  mirrored {'private' if repo['private'] else 'public '} {name}")
            added += 1
        except urllib.error.HTTPError as e:
            print(f"  FAILED   {name}: {e.code} {e.read().decode()[:150]}")
            failed += 1
    print(f"\n{added} added, {skipped} already there, {failed} failed.")
    if not gh_token:
        print("Private repos need:  python3 ~/Portfolio/cluster/forgejo/mirror-github.py --private")


main()
