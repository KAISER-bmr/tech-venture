import { Link } from 'react-router-dom'

import {
  Rocket,
  CodeXml,
  UsersRound,
  ArrowRight,
} from 'lucide-react'

import type { LucideIcon } from 'lucide-react'

import { events } from '../data/events'
import type { EventId } from '../data/events'

import '../styles/InfoPages.css'
import '../styles/Registration.css'

// Event-specific registration icons
const registrationIcons: Record<EventId, LucideIcon> = {
  'startup-conclave': Rocket,
  'hackathon': CodeXml,
  'job-fair': UsersRound,
}

function RegisterPage() {
  return (
    <div className="page-container info-page">

      {/* Registration page introduction */}
      <section className="info-hero">

        <p className="info-eyebrow">
          TECHVENTURE 2027
        </p>

        <h1 className="info-title">
          Choose Your <span>Opportunity.</span>
        </h1>

        <p className="info-description">
          Select the event you wish to participate in.
          Registration is free for all three events.
        </p>

      </section>

      {/* Individual event registration options */}
      <div className="registration-options">

        {events.map((event) => {
          const Icon = registrationIcons[event.id]

          return (
            <article
              key={event.id}
              className="registration-option"
            >

              {/* Event identity */}
              <div className="registration-option-icon">

                <Icon
                  size={36}
                  strokeWidth={1.5}
                  aria-hidden="true"
                />

              </div>

              <h2>{event.title}</h2>

              <p className="registration-option-description">
                {event.description}
              </p>

              {/* Individual or team participation */}
              <div className="registration-format">

                <UsersRound size={18} aria-hidden="true" />

                <span>{event.format}</span>

              </div>

              {/* Link to event-specific registration form */}
              <Link
                to={event.registrationPath}
                className="glass-button registration-option-action"
              >
                Register Free

                <ArrowRight size={18} aria-hidden="true" />
              </Link>

            </article>
          )
        })}

      </div>

      {/* Registration assistance */}
      <div className="registration-help">

        <p>Have questions about registration?</p>

        <Link to="/faqs">
          View Frequently Asked Questions
        </Link>

      </div>

    </div>
  )
}

export default RegisterPage