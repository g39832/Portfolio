# graysoncodes.org

My portfolio, blog and the Kubernetes homelab that runs them. A push to `main` builds the site and publishes multi-arch container images.

**Live:** [graysoncodes.org](https://www.graysoncodes.org) · [Cluster status](https://www.graysoncodes.org/status/) · [Blog](https://www.graysoncodes.org/blog) · [Homelab case study](https://www.graysoncodes.org/case-studies/homelab/)

![The homelab start page, with live checks for each app and CPU and memory for each node](my-react-app/public/Homelab.jpg)

## What's in here

| Folder | What it is | Built with |
|---|---|---|
| [`my-react-app/`](my-react-app) | The portfolio site, project case studies and live status page | React, Vite |
| [`blog/`](blog) | The blog and its private editor ([docs](blog/README.md)) | Python, Flask, SQLite, pytest |
| [`cluster/`](cluster) | Everything the homelab runs ([docs](cluster/README.md)) | k3s, Argo CD, Prometheus, Grafana, Loki |
| [`cluster/sandbox/`](cluster/sandbox) | A DevOps course I built to teach myself, with practice terminals | Python, Docker |
| [`cluster/jobkit/`](cluster/jobkit) | A job-search helper that finds postings and tracks applications | Python standard library, JavaScript |
| [`resume/`](resume) | Builds three one-page resume PDFs from one source | Python, headless Chrome |

## How it runs

```
Visitor -> Cloudflare -> Cloudflare Tunnel -> k3s cluster -> nginx (portfolio) -> Flask (blog)

git push -> GitHub Actions -> images on GHCR
         -> Argo CD -> manifests in cluster/k8s
```

- **Hosting:** a three-node k3s cluster made of a mini PC and two Raspberry Pis. The site is reached through an outbound tunnel, so the home network has no open ports.
- **Deploys:** Argo CD applies the manifests from this repo. Secrets are committed only in encrypted form, with Sealed Secrets.
- **Monitoring:** Prometheus, Grafana and Loki, with alerts sent to Discord and my phone.
- **Backups:** nightly, encrypted and stored off-site with restic and Backblaze B2.

## Checks

[`checks.yml`](.github/workflows/checks.yml) runs on every pull request and every push to `main`:

- lints and builds the site
- runs the blog's tests
- validates the Kubernetes manifests with kubeconform
- lints the Dockerfiles with hadolint
- scans for leaked secrets and misconfiguration with Trivy

## Run it locally

The portfolio (Node 24):

```bash
cd my-react-app
npm install
npm run dev
```

The blog's tests (Python 3.13):

```bash
cd blog
pip install -r requirements-dev.txt
python -m pytest -q
```

To run the blog itself, see [local development](blog/README.md#17-local-development).

## Contact

Grayson Cox · [LinkedIn](https://www.linkedin.com/in/grayson-cox-4828b3345) · [Hiring?](https://www.graysoncodes.org/hire/)
