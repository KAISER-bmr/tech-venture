import { Link } from 'react-router-dom'

import {
  ArrowUpRight,
  CalendarDays,
  MapPin,
  UsersRound,
} from 'lucide-react'

import { events } from '../data/events'
import type { EventId } from '../data/events'

import '../styles/InfoPages.css'

// Event descriptions can be updated as details are finalized
const eventDescriptions: Record<EventId, string> = {
  'startup-conclave':
    'A platform for aspiring entrepreneurs and startup teams to present ideas, explore opportunities and connect with the entrepreneurial ecosystem.',

  'hackathon':
    'A 36-hour innovation challenge where participants collaborate, solve problems and develop technology-driven solutions.',

  'job-fair':
    'An opportunity for aspiring professionals to explore career prospects and connect with potential employers.',
}

function AboutPage() {
  return (
    <div className="page-container info-page">

      {/* Page introduction */}
      <section className="info-hero">

        <p className="info-eyebrow">
          PCU'S TECHVENTURE 2027
        </p>

        <h1 className="info-title">
          Where Innovation
          <span> Meets Opportunity.</span>
        </h1>

        <p className="info-description">
          Three days of innovation, entrepreneurship and career
          opportunities at Pimpri Chinchwad University.
        </p>

        <Link to="/register" className="glass-button info-action">
          Register Free
          <ArrowUpRight size={18} aria-hidden="true" />
        </Link>

      </section>

      {/* About the event */}
      <section className="info-section">

        <h2 className="info-section-title">
          What is TechVenture?
        </h2>

        <p className="info-body-text">
          TechVenture 2027 is a three-day technology event
          designed to bring together students, innovators,
          entrepreneurs and aspiring professionals.
        </p>

        <p className="info-body-text">
          Through three distinct experiences, TechVenture
          aims to bridge the gap between creative ideas,
          practical innovation and real-world opportunities.
        </p>

      </section>

      {/* Three flagship events */}
      <section className="info-section">

        <h2 className="info-section-title">
          Three Events. One Future.
        </h2>

        <div className="info-grid">

          {events.map((event) => (
            <article key={event.id} className="info-panel">

              <h3>{event.title}</h3>

              <p>{eventDescriptions[event.id]}</p>

              <Link to={event.path} className="info-link">
                Explore Event
                <ArrowUpRight size={16} aria-hidden="true" />
              </Link>

            </article>
          ))}

        </div>

      </section>

      {/* Participation guidelines */}
      <section className="info-section">

        <h2 className="info-section-title">
          Participation & Registration
        </h2>

        <div className="info-panel">

          <ul className="info-list">

            <li>
              Registration is free for all three events.
            </li>

            <li>
              Hackathon teams can include up to four members,
              including the team leader.
            </li>

            <li>
              Startup Conclave participants can register
              individually or as a team.
            </li>

            <li>
              Job Fair participants register individually,
              with an option to upload their resume.
            </li>

          </ul>

          <Link to="/register" className="info-link">
            Explore Registration
            <ArrowUpRight size={16} aria-hidden="true" />
          </Link>

        </div>

      </section>

      {/* Event schedule and venue */}
      <section className="info-section">

        <h2 className="info-section-title">
          Event Details
        </h2>

        <div className="info-grid">

          <article className="info-panel">

            <CalendarDays
              className="info-icon"
              size={30}
              aria-hidden="true"
            />

            <h3>Event Schedule</h3>

            <p>
              Three-day event. Official dates and the detailed
              schedule will be announced soon.
            </p>

          </article>

          <article className="info-panel">

            <MapPin
              className="info-icon"
              size={30}
              aria-hidden="true"
            />

            <h3>Venue</h3>

            <p>Pimpri Chinchwad University, Pune.</p>

          </article>

          <article className="info-panel">

            <UsersRound
              className="info-icon"
              size={30}
              aria-hidden="true"
            />

            <h3>Organising Team</h3>

            <p>
              Organising team and coordinator details
              will be announced soon.
            </p>

          </article>

        </div>

      </section>

      {/* Official rules */}
      <section className="info-section">

        <h2 className="info-section-title">
          Rules & Guidelines
        </h2>

        <div className="info-panel">

          <p>
            Detailed eligibility criteria, event rules,
            judging criteria and participation guidelines
            will be published once finalized.
          </p>

        </div>

      </section>

      {/* Participant support */}
      <section id="contact" className="info-section">

        <h2 className="info-section-title">
          Contact & Support
        </h2>

        <div className="info-panel">

          <p>
            Official contact information will be available soon.
          </p>

          <Link to="/faqs" className="info-link">
            Frequently Asked Questions
            <ArrowUpRight size={16} aria-hidden="true" />
          </Link>

        </div>

      </section>

    </div>
  )
}

export default AboutPage