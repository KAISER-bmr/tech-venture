import { Handshake } from 'lucide-react'

import '../styles/InfoPages.css'
import '../styles/Announcements.css'

function SponsorsPage() {
  return (
    <div className="page-container info-page">

      {/* Sponsor page branding */}
      <section className="info-hero">

        <p className="info-eyebrow">
          TECHVENTURE 2027
        </p>

        <h1 className="info-title">
          Sponsors <span>& Partners.</span>
        </h1>

      </section>

      {/* Placeholder until official sponsors are revealed */}
      <section className="sponsors-announcement">

        <div className="sponsors-emblem">

          <Handshake
            size={58}
            strokeWidth={1.2}
            aria-hidden="true"
          />

        </div>

        <h2>Coming Soon</h2>

        <p>
          Our official sponsors and partners will be
          revealed soon.
        </p>

      </section>

    </div>
  )
}

export default SponsorsPage