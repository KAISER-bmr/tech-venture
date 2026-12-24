import { Link } from 'react-router-dom'

import {
  House,
  ArrowUpRight,
  Radar,
} from 'lucide-react'

import '../styles/InfoPages.css'
import '../styles/NotFound.css'

function NotFoundPage() {
  return (
    <div className="page-container info-page">

      <section className="not-found-panel">

        {/* Animated spatial radar */}

        <div className="not-found-radar">

          <div className="radar-ring radar-ring-one" />
          <div className="radar-ring radar-ring-two" />

          <Radar
            size={52}
            strokeWidth={1.3}
            aria-hidden="true"
          />

        </div>

        {/* Chrome error code */}

        <p className="not-found-code" aria-hidden="true">
          404
        </p>

        <h1>Page Not Found</h1>

        <p className="not-found-description">
          The page you are looking for may have been moved
          or does not exist.
        </p>

        {/* Navigation actions */}

        <div className="not-found-actions">

          <Link to="/" className="glass-button">

            <House size={18} aria-hidden="true" />

            Back to Homepage

          </Link>

          <Link to="/about" className="glass-button">

            About TechVenture

            <ArrowUpRight size={18} aria-hidden="true" />

          </Link>

        </div>

      </section>

    </div>
  )
}

export default NotFoundPage