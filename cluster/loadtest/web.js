// k6 load test for graysoncodes.org, run INSIDE the cluster (see README.md).
// It talks to the web Service directly, so it measures nginx + the blog, not Cloudflare,
// and CrowdSec never sees it as an attack.
import http from 'k6/http'
import { check, sleep } from 'k6'

const BASE = __ENV.BASE || 'http://web.graysoncodes.svc.cluster.local:8080'

export const options = {
  stages: [
    { duration: '30s', target: 10 },  // ramp up to 10 visitors
    { duration: '1m', target: 25 },   // hold a busy minute
    { duration: '20s', target: 0 },   // ramp down
  ],
  // The test fails if these aren't met: this is the site's promise.
  thresholds: {
    http_req_failed: ['rate<0.01'],             // fewer than 1% errors
    'http_req_duration{page:home}': ['p(95)<300'], // 95% of homepage loads under 300 ms
    'http_req_duration{page:blog}': ['p(95)<800'],
  },
}

export default function () {
  const home = http.get(`${BASE}/`, { tags: { page: 'home' } })
  check(home, { 'home 200': (r) => r.status === 200 })
  const blog = http.get(`${BASE}/blog`, { tags: { page: 'blog' } })
  check(blog, { 'blog 200': (r) => r.status === 200 })
  http.get(`${BASE}/status/`, { tags: { page: 'status' } })
  sleep(1)
}
