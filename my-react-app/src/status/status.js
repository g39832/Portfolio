// /status/: draws /api/lab (cluster/k8s/21-labstatus.yaml) and refreshes it every minute.
const $ = (id) => document.getElementById(id)
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])

function ago(sec) {
  if (!sec) return 'never'
  const d = Math.max(0, Date.now() / 1000 - sec)
  if (d < 90) return 'just now'
  if (d < 5400) return `${Math.round(d / 60)} min ago`
  if (d < 172800) return `${Math.round(d / 3600)} h ago`
  return `${Math.round(d / 86400)} days ago`
}

function draw(lab) {
  const nodesUp = lab.nodes.filter((n) => n.ready).length
  const appsDown = lab.apps.filter((a) => a.known && !a.up)
  const allGood = nodesUp === lab.nodes.length && appsDown.length === 0
  $('banner-dot').className = 'dot ' + (allGood ? 'ok' : nodesUp ? 'warn' : 'bad')
  const nodesDown = lab.nodes.filter((n) => !n.ready).map((n) => n.label)
  const parts = [...nodesDown, ...appsDown.map((a) => a.name)]
  $('banner-text').textContent = allGood
    ? 'All systems running'
    : `${parts.length === 1 ? 'Down right now' : `${parts.length} things down right now`}: ${parts.join(', ')}`

  $('nodes').innerHTML = lab.nodes
    .map(
      (n) => `<div class="card">
        <div class="node-head"><span class="dot ${n.ready ? 'ok' : 'bad'}"></span>${esc(n.label)}</div>
        <div class="kv"><span>CPU</span><span>${n.cpu}%</span></div><div class="bar"><i style="width:${Math.min(100, n.cpu)}%"></i></div>
        <div class="kv"><span>Memory</span><span>${n.mem}%</span></div><div class="bar"><i style="width:${Math.min(100, n.mem)}%"></i></div>
      </div>`,
    )
    .join('')

  const d = lab.deploy
  const stat = (big, small) => `<div class="card"><strong>${esc(big)}</strong><p>${small}</p></div>`
  $('stats').innerHTML = [
    stat(`${lab.workloads.running}/${lab.workloads.total}`, 'workloads running'),
    stat(lab.pods, 'pods running'),
    stat(`${lab.backups.ok}/${lab.backups.total}`, `nightly backups OK in the last 30 h · last ${esc(ago(lab.backups.last))}`),
    d
      ? stat(d.health === 'Healthy' && d.sync === 'Synced' ? 'Synced' : d.sync || '?', `Argo CD deploy · commit <a href="https://github.com/g39832/Portfolio/commit/${esc(d.revision)}"><code>${esc(d.revision)}</code></a>${d.at ? ' · ' + esc(ago(Date.parse(d.at) / 1000)) : ''}`)
      : stat('—', 'Argo CD not reachable'),
  ].join('')

  let group = ''
  $('apps').innerHTML = lab.apps
    .map((a) => {
      const head = a.group !== group ? `<tr class="group"><td colspan="2">${esc((group = a.group))}</td></tr>` : ''
      const cls = !a.known ? '' : a.up ? 'ok' : 'bad'
      const up = a.uptime7d == null ? '—' : `${a.uptime7d.toFixed(a.uptime7d >= 99.995 ? 0 : 2)}%`
      return `${head}<tr><td><span class="dot ${cls}"></span>${esc(a.name)}</td><td class="num">${up}</td></tr>`
    })
    .join('')
  $('updated').textContent = new Date(lab.updated * 1000).toLocaleTimeString()
}

async function load() {
  try {
    const r = await fetch('/api/lab', { cache: 'no-store' })
    if (!r.ok) throw new Error(r.status)
    draw(await r.json())
  } catch {
    $('banner-dot').className = 'dot warn'
    $('banner-text').innerHTML = '<span class="err">Could not reach the cluster\'s monitoring right now. The site itself is up, since you are reading this.</span>'
  }
}

load()
setInterval(load, 60000)
