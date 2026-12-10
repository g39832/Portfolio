import { useEffect, useState } from 'react'

// One live line from the homelab under the hero: nodes up, last deploy, backups.
// Reads /api/lab (cluster/k8s/21-labstatus.yaml); shows nothing if it can't be reached.
function ago(sec) {
  const d = Math.max(0, Date.now() / 1000 - sec)
  if (d < 5400) return `${Math.max(1, Math.round(d / 60))} min ago`
  if (d < 172800) return `${Math.round(d / 3600)} h ago`
  return `${Math.round(d / 86400)} days ago`
}

export default function LabStrip() {
  const [lab, setLab] = useState(null)

  useEffect(() => {
    let alive = true
    const load = () =>
      fetch('/api/lab')
        .then((r) => (r.ok ? r.json() : null))
        .then((j) => alive && j && setLab(j))
        .catch(() => {})
    load()
    const t = setInterval(load, 60000)
    return () => {
      alive = false
      clearInterval(t)
    }
  }, [])

  if (!lab) return null
  const up = lab.nodes.filter((n) => n.ready).length
  const ok = up === lab.nodes.length
  const deployAt = lab.deploy?.at ? Date.parse(lab.deploy.at) / 1000 : null

  return (
    <a className="lab-strip" href="/status/" aria-label="Live homelab status">
      <span className={`lab-dot ${ok ? 'ok' : 'warn'}`} aria-hidden="true" />
      <span className="lab-live">Live from my homelab</span>
      <span>
        {up}/{lab.nodes.length} nodes up
      </span>
      <span>{lab.workloads.running} workloads</span>
      {lab.backups.total > 0 && (
        <span>
          backups {lab.backups.ok}/{lab.backups.total} OK
        </span>
      )}
      {deployAt && <span>last deploy {ago(deployAt)}</span>}
    </a>
  )
}
