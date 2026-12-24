import { Link } from 'react-router-dom'

import {
  ArrowUpRight,
  MapPin,
  CalendarDays,
} from 'lucide-react'

import '../styles/AboutPreview.css'

function AboutPreview() {
  return (
    <section
      className="page-container section-spacing about-preview"
      aria-labelledby="about-preview-title"
    >

      <div className="about-preview-layout">

        {/* Event introduction */}
        <div className="about-preview-content">

          <h2
            id="about-preview-title"
            className="about-preview-title"
          >
            Where ideas become
            <span> opportunities.</span>
          </h2>

          <p className="about-preview-description">
            TechVenture 2027 is a three-day technology,
            entrepreneurship and career event hosted by
            Pimpri Chinchwad University.
          </p>

          <p className="about-preview-description">
            Bringing together innovators, developers,
            entrepreneurs and aspiring professionals through
            a Startup Conclave, a 36-Hour Hackathon and a Job Fair.
          </p>

          <Link
            to="/about"
            className="glass-button about-preview-link"
          >
            About TechVenture

            <ArrowUpRight size={18} aria-hidden="true" />
          </Link>

        </div>

        {/* Event logistics */}
        <div className="about-preview-panel">

          <div className="about-detail">

            <div className="about-detail-icon">
              <MapPin size={26} strokeWidth={1.5} />
            </div>

            <div>
              <p className="about-detail-label">Venue</p>

              <h3>PCU, Pune</h3>

              <p>Pimpri Chinchwad University</p>
            </div>

          </div>

          <div className="about-detail">

            <div className="about-detail-icon">
              <CalendarDays size={26} strokeWidth={1.5} />
            </div>

            <div>
              <p className="about-detail-label">Event dates</p>

              <h3>Coming Soon</h3>

              <p>Official dates to be announced.</p>
            </div>

          </div>

        </div>

      </div>

    </section>
  )
}

export default AboutPreview