# Load test (k6), run inside the cluster

`bash cluster/loadtest/run.sh` on any machine with kubectl (the Pi 5): it loads `web.js` into a ConfigMap,
starts a one-off k6 Job on the mini PC, follows its output and says PASSED or FAILED.

Why inside the cluster and not in GitHub Actions: traffic from GitHub's runners would come through Cloudflare,
and CrowdSec would (correctly) ban a burst of requests from one cloud IP. Inside the cluster k6 hits the `web`
Service directly, so the result measures nginx, the static site and the blog, and the thresholds in `web.js`
(under 1% errors, homepage p95 under 300 ms) are the pass/fail line.

Watch it live in Grafana (Kubernetes / Compute Resources / Namespace (Pods), namespace graysoncodes) while it runs.
