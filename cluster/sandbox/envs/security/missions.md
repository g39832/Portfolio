# Security
Small, real security habits. Files to look at are in ~/files and ~/project. Answers go in ~/answers/.

## Secrets are only base64
~/files/secret.yaml is a Kubernetes Secret. Decode the password and save it to ~/answers/password.txt. (Anyone who can read a Secret can do this, which is why they never go in Git.)
hint: grep password ~/files/secret.yaml
hint: grep password: ~/files/secret.yaml | awk '{print $2}' | base64 -d > ~/answers/password.txt
check: [ "$(tr -d ' \n' < answers/password.txt)" = "$(grep password: files/secret.yaml | awk '{print $2}' | base64 -d)" ]
solve: grep password: ~/files/secret.yaml | awk '{print $2}' | base64 -d > ~/answers/password.txt

## Least privilege, for real
This terminal's kubectl account can read most things. Can it read Secrets in the ledger namespace? Save yes or no to ~/answers/secrets.txt. Then try kubectl get secrets -n ledger and see what happens.
hint: kubectl auth can-i get secrets -n ledger
hint: kubectl auth can-i --list -n ledger | head -20
check: [ "$(tr -d ' \n' < answers/secrets.txt)" = "$(kubectl auth can-i get secrets -n ledger 2>/dev/null)" ]
solve: kubectl auth can-i get secrets -n ledger > ~/answers/secrets.txt

## Verify a download
Before you run something you downloaded, check its hash against the one the project publishes. Save the SHA-256 of ~/files/release.tar.gz (just the hash) to ~/answers/sha256.txt.
hint: sha256sum ~/files/release.tar.gz
hint: sha256sum ~/files/release.tar.gz | cut -d' ' -f1 > ~/answers/sha256.txt
check: [ "$(tr -d ' \n' < answers/sha256.txt)" = "$(sha256sum files/release.tar.gz | cut -d' ' -f1)" ]
solve: sha256sum ~/files/release.tar.gz | cut -d' ' -f1 > ~/answers/sha256.txt

## Find the leaked key
Someone committed a cloud key into ~/project. AWS keys start with AKIA. Find which file has it and save the file name (just the name, like app.env) to ~/answers/leak.txt.
hint: grep -rn AKIA ~/project
check: [ "$(tr -d ' \n' < answers/leak.txt)" = "$(basename "$(grep -rl AKIA project | head -1)")" ]
solve: basename "$(grep -rl AKIA ~/project | head -1)" > ~/answers/leak.txt

## Make an SSH key
Make an ed25519 SSH key at ~/.ssh/id_ed25519 with the comment "sandbox" (press Enter for no passphrase, or set one). Look at the .pub file: that's the half you give to servers and GitHub.
hint: ssh-keygen -t ed25519 -C sandbox -f ~/.ssh/id_ed25519
check: [ -f .ssh/id_ed25519 ] && grep -q ' sandbox$' .ssh/id_ed25519.pub
solve: mkdir -p ~/.ssh && rm -f ~/.ssh/id_ed25519 ~/.ssh/id_ed25519.pub && ssh-keygen -q -t ed25519 -N '' -C sandbox -f ~/.ssh/id_ed25519

## SSH folder permissions
SSH refuses keys other people can read. Make ~/.ssh 700 and the private key 600.
hint: chmod 700 ~/.ssh && chmod 600 ~/.ssh/id_ed25519 && ls -la ~/.ssh
check: [ "$(stat -c %a .ssh | grep -o "...$")" = 700 ] && [ "$(stat -c %a .ssh/id_ed25519 | grep -o "...$")" = 600 ]
solve: chmod 700 ~/.ssh && chmod 600 ~/.ssh/id_ed25519

## A strong random password
Generate a random password with openssl (at least 24 random bytes) and save it to ~/answers/strong.txt.
hint: openssl rand -base64 24 > ~/answers/strong.txt
check: [ "$(tr -d '\n' < answers/strong.txt | wc -c)" -ge 32 ]
solve: openssl rand -base64 24 > ~/answers/strong.txt

## Not root
Containers shouldn't run as root. Save the user ID this terminal runs as to ~/answers/uid.txt, then look at how your real apps are set up: kubectl get pod -n start -o yaml | grep -A5 securityContext.
hint: id -u > ~/answers/uid.txt
check: [ "$(tr -d ' \n' < answers/uid.txt)" = "$(id -u)" ] && [ "$(id -u)" != 0 ]
solve: id -u > ~/answers/uid.txt

## Find the watchman
CrowdSec watches your site's logs. Find its pods in the cluster and save how many crowdsec pods are running to ~/answers/crowdsec.txt.
hint: kubectl get pods -A | grep -i crowdsec
hint: kubectl get pods -A --no-headers | grep -ci crowdsec > ~/answers/crowdsec.txt
check: [ "$(tr -d ' \n' < answers/crowdsec.txt)" = "$(kubectl get pods -A --no-headers 2>/dev/null | grep -ci crowdsec)" ]
solve: kubectl get pods -A --no-headers | grep -ci crowdsec > ~/answers/crowdsec.txt
