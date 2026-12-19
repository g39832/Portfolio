import CaseStudyLayout from './CaseStudyLayout'
import Reveal from '../Reveal'

const facts = [
  { value: '88', label: 'free, legal books' },
  { value: '~20×', label: 'real time, audio on a GPU' },
  { value: '85 s → 11 s', label: 'slowest PDF to first page' },
  { value: '0', label: 'pages open to the internet' },
]

const stack = ['Python', 'SQLite', 'JavaScript', 'Service Worker', 'IndexedDB', 'epub.js', 'pdf.js', 'Kokoro TTS', 'NVIDIA GPU', 'Docker', 'k3s (Kubernetes)', 'pikepdf', 'pypdf', 'restic', 'Backblaze B2', 'Tailscale']

const problems = [
  {
    title: 'Only books that are free on purpose',
    body: 'Book Scout searches a short list of trusted sources every week (open textbooks, Project Gutenberg, Standard Ebooks, authors’ own Creative Commons releases) for the topics I’m studying. It never adds random web results on its own, refuses files that turn out to be a “buy the book” page or a licence, and skips anything that is only on a lending site. Every book is downloaded and kept on my server, so nothing depends on a link staying up.',
    tag: 'Curation · licensing',
  },
  {
    title: 'A reader that works offline on a phone',
    body: 'I mostly read on my phone, so the app is mobile-first and installable. A service worker caches the app and the books I open, and notes, highlights and my reading position are saved to IndexedDB and sent to the server when the phone is back online. EPUBs open in epub.js, PDFs in pdf.js, and messy EPUBs are repaired on the server first (stray control characters and unclosed tags used to break whole chapters).',
    tag: 'PWA · offline-first',
  },
  {
    title: 'Every book is an audiobook',
    body: 'The phone’s built-in voice sounded robotic, so I run Kokoro, an open-source neural voice, on my own hardware. A background worker splits each book into chapters and paragraphs, has each one read with natural pauses between them, and joins the clips into one MP3 per chapter with exact start times. The player keeps your place to the second, works on the lock screen and in the car, and has speed, sleep timer and chapter controls.',
    tag: 'Text to speech',
  },
  {
    title: 'Borrowing a gaming GPU',
    body: 'On the mini PC’s CPU the voice made about 1.9 minutes of audio per minute, so a long book took half a day. My laptop has an NVIDIA RTX 3050, so I run the voice server in Docker on it with GPU access. The app tries each voice server in order: the laptop first, and the cluster’s own voice if the laptop is off or asleep. Audiobooks now come out at about 20 times real time, and nothing breaks when the laptop goes away.',
    tag: 'GPU offload · failover',
  },
  {
    title: 'Accounts for the household',
    body: 'Each person gets their own library, progress, notes and shelves, while the books and audio are shared. Passwords are hashed with scrypt, session tokens are stored only as hashes, sign-in attempts are rate-limited, and new people join with a one-time invite. The whole app is reachable only over my private network.',
    tag: 'Auth · multi-user',
  },
]

const lessons = [
  ['The voice server that ran out of memory every ten minutes', 'Kubernetes kept killing the voice pod for using too much memory. The model wasn’t growing: glibc was keeping freed memory for itself, about 100 MB a minute. Two environment variables (MALLOC_ARENA_MAX and a lower trim threshold) kept it flat at about 1.3 GB, with no change in speed.'],
  ['“Voice is down” while it was busy working', 'The readiness check gave the voice server one second to answer, but while it read a long paragraph it took several seconds. Kubernetes marked it unready, and the app gave up on it. A longer timeout and a few more allowed failures fixed it.'],
  ['A PDF that took 85 seconds to open', 'pdf.js checks the last page before showing the first, and some LaTeX PDFs scatter their pages through the whole file, so a phone downloaded about 20 MB first. The server now repacks each PDF with pikepdf and checks that the page count, outline and text still match the original. The slowest one dropped to about 11 seconds on a slow connection.'],
  ['The Wi-Fi was the bottleneck', 'Both machines were on 2.4 GHz Wi-Fi at well under 1 MB/s between them. Moving the mini PC to 5 GHz roughly tripled it.'],
  ['A phone that opened the wrong book', 'SQLite reuses a deleted row’s id, and phones had cached the old book under that id. Book ids are now never reused, and the service worker clears the stale ones.'],
  ['Filling a disk with a 20 GB image', 'While setting up the GPU voice, pulling a large image filled my laptop’s drive and crashed Docker. I freed space from package caches, restarted it, and used an image that was already on disk. Now I check free space before pulling anything big.'],
]

const AudioDiagram = () => (
  <svg className="cs-diagram" viewBox="0 0 760 300" role="img" aria-labelledby="bs-diagram-title">
    <title id="bs-diagram-title">
      Phones and computers reach Book Scout over a private network. Book Scout runs in the k3s cluster with its books on an SSD. A background worker sends paragraphs to the GPU voice on the laptop first, and to the cluster voice if the laptop is off. Finished chapters are saved as MP3s, and the books are backed up every night to Backblaze B2.
    </title>
    <defs>
      <marker id="bs-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M0 0 10 5 0 10z" className="cs-diagram-arrowhead" />
      </marker>
    </defs>

    <g className="cs-diagram-group">
      <rect x="200" y="8" width="320" height="270" rx="18" />
      <text x="212" y="272">k3s cluster · mini PC</text>
    </g>

    <g className="cs-diagram-node">
      <rect x="10" y="100" width="160" height="70" rx="14" />
      <text x="90" y="130">Phone / PC</text>
      <text x="90" y="150" className="cs-diagram-sub">offline reader</text>
    </g>
    <g className="cs-diagram-node cs-diagram-main">
      <rect x="230" y="30" width="260" height="70" rx="16" />
      <text x="360" y="60">Book Scout</text>
      <text x="360" y="80" className="cs-diagram-sub">Python + SQLite</text>
    </g>
    <g className="cs-diagram-node">
      <rect x="230" y="130" width="120" height="62" rx="14" />
      <text x="290" y="157">Audio</text>
      <text x="290" y="176" className="cs-diagram-sub">worker</text>
    </g>
    <g className="cs-diagram-node">
      <rect x="370" y="130" width="120" height="62" rx="14" />
      <text x="430" y="157">CPU voice</text>
      <text x="430" y="176" className="cs-diagram-sub">fallback</text>
    </g>
    <g className="cs-diagram-node">
      <rect x="230" y="208" width="260" height="44" rx="14" />
      <text x="360" y="235">Books + chapter MP3s</text>
    </g>
    <g className="cs-diagram-node cs-diagram-main">
      <rect x="570" y="40" width="180" height="76" rx="14" />
      <text x="660" y="72">Laptop GPU</text>
      <text x="660" y="92" className="cs-diagram-sub">RTX 3050 · ~20×</text>
    </g>
    <g className="cs-diagram-node">
      <rect x="570" y="190" width="180" height="62" rx="14" />
      <text x="660" y="217">Backblaze B2</text>
      <text x="660" y="236" className="cs-diagram-sub">nightly, encrypted</text>
    </g>

    <g className="cs-diagram-edge" markerEnd="url(#bs-arrow)">
      <path d="M170 125C200 110 205 70 226 66" />
      <path d="M290 100V126" />
      <path d="M330 130C350 112 500 114 566 90" />
      <path d="M350 172H366" />
      <path d="M290 192V204" />
      <path d="M490 230H566" />
    </g>
    <text x="178" y="98" className="cs-diagram-label">private</text>
    <text x="500" y="110" className="cs-diagram-label">first</text>
    <text x="500" y="222" className="cs-diagram-label">backup</text>
  </svg>
)

function BookScoutCaseStudy() {
  return (
    <CaseStudyLayout>
      <Reveal>
        <p className="eyebrow">Case study · Full-stack / self-hosted</p>
        <h1 className="cs-title">
          Book Scout: a private library where <span className="gradient-name">every book is also an audiobook</span>
        </h1>
        <p className="cs-lede">
          I wanted one place to read and listen to the free books I’m learning from: open textbooks on Linux,
          networking and Kubernetes, plus Creative Commons science fiction. Book Scout finds them, keeps a copy of each
          on my own server, lets me read them offline on my phone, and turns every one into an audiobook with a
          natural voice, made on my own hardware.
        </p>
        <div className="cs-actions">
          <a className="btn btn-primary" href="#gpu">How the GPU fits in</a>
          <a className="btn btn-outline" href="https://github.com/g39832/Portfolio/tree/main/cluster/library" target="_blank" rel="noreferrer">
            Browse the code
          </a>
        </div>
      </Reveal>

      <Reveal delay={100}>
        <dl className="cs-facts">
          {facts.map((fact) => (
            <div key={fact.label}>
              <dt>{fact.label}</dt>
              <dd>{fact.value}</dd>
            </div>
          ))}
        </dl>
      </Reveal>

      <Reveal>
        <figure className="cs-video">
          <img src="/BookScout.jpg" alt="Book Scout's home page: books being read, books being listened to, and recently opened covers" loading="lazy" />
          <figcaption>The home page: what I’m reading, what I’m listening to, and the weekly search for new free books.</figcaption>
        </figure>
      </Reveal>

      <section className="cs-section" aria-labelledby="before">
        <Reveal>
          <h2 id="before">Where it started</h2>
          <div className="cs-compare">
            <div className="cs-card">
              <h3>Bookmarks and browser tabs</h3>
              <ul>
                <li>Free books scattered across a dozen websites</li>
                <li>Links that moved or disappeared</li>
                <li>No way to keep my place across phone and PC</li>
                <li>Read-aloud that sounded like a robot</li>
                <li>Nothing worked without internet</li>
              </ul>
            </div>
            <div className="cs-card cs-card-after">
              <h3>Book Scout</h3>
              <ul>
                <li>A weekly search of trusted free sources, by topic</li>
                <li>Every book kept on my server and backed up</li>
                <li>Progress, notes and highlights synced per person</li>
                <li>Whole audiobooks in a natural voice, made ahead</li>
                <li>Reads and plays offline on a phone</li>
              </ul>
            </div>
          </div>
        </Reveal>
      </section>

      <section className="cs-section" aria-labelledby="gpu">
        <Reveal>
          <h2 id="gpu">How it fits together</h2>
          <p>
            Book Scout is a small Python server with SQLite and plain JavaScript pages, running in my homelab’s k3s
            cluster. The audio worker turns books into chapters in the background, in the order I’m most likely to
            listen to them: books I’ve started first, then stories, then long technical books. It sends paragraphs to
            the fastest voice server that answers, which is the GPU in my laptop when it’s on.
          </p>
          <AudioDiagram />
        </Reveal>
      </section>

      <section className="cs-section" aria-labelledby="hard">
        <Reveal>
          <h2 id="hard">The hard parts</h2>
        </Reveal>
        <div className="cs-problems">
          {problems.map((problem, index) => (
            <Reveal key={problem.title} delay={index * 80}>
              <article className="cs-card">
                <span className="cs-tag">{problem.tag}</span>
                <h3>{problem.title}</h3>
                <p>{problem.body}</p>
              </article>
            </Reveal>
          ))}
        </div>
      </section>

      <Reveal>
        <figure className="cs-video">
          <img src="/BookScout-player.jpg" alt="The audiobook player on a phone: the sentence being read, a progress bar, skip buttons, speed, sleep timer and chapters" loading="lazy" style={{ maxWidth: 390, margin: '0 auto', display: 'block' }} />
          <figcaption>The player on a phone shows the sentence being read, with speed, sleep timer and chapters.</figcaption>
        </figure>
      </Reveal>

      <section className="cs-section" aria-labelledby="broke">
        <Reveal>
          <h2 id="broke">Things that broke, and what they taught me</h2>
          <dl className="cs-lessons">
            {lessons.map(([what, why]) => (
              <div key={what}>
                <dt>{what}</dt>
                <dd>{why}</dd>
              </div>
            ))}
          </dl>
        </Reveal>
      </section>

      <section className="cs-section" aria-labelledby="result">
        <Reveal>
          <h2 id="result">The result</h2>
          <p>
            Nearly ninety free books on the subjects I’m studying, all stored at home, readable offline, and each
            one turning into a full audiobook. A 600-page technical book that used to take half a day to voice now takes
            about an hour, and if the laptop is off the cluster quietly carries on by itself. Everything is backed up
            off-site every night.
          </p>
          <ul className="project-tags cs-stack" aria-label="Tech stack">
            {stack.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </Reveal>
      </section>

      <Reveal>
        <div className="cs-footer-cta">
          <a className="btn btn-primary" href="/#projects">← Back to all projects</a>
          <a className="btn btn-outline" href="/#contact">Ask me about it</a>
        </div>
      </Reveal>
    </CaseStudyLayout>
  )
}

export default BookScoutCaseStudy
