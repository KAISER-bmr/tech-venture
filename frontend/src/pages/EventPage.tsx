import { Link } from 'react-router-dom'
import type { PointerEvent as ReactPointerEvent } from 'react'

import {
  UsersRound,
  MapPin,
  Ticket,
  ArrowUpRight,
  CheckCircle2,
  CalendarDays,
} from 'lucide-react'

import startupHero from '../assets/startup-hero.webp'
import hackathonHero from '../assets/hackathon-hero.webp'
import jobFairHero from '../assets/job-fair-hero.webp'

import type { EventDetails, EventId } from '../data/events'

import '../styles/InfoPages.css'
import '../styles/EventPage.css'

// Assign individual artwork to every event

const eventArtwork: Record<EventId, string> = {
  'startup-conclave': startupHero,
  'hackathon': hackathonHero,
  'job-fair': jobFairHero,
}

interface EventPageProps {
  event: EventDetails
}

function EventPage({ event }: EventPageProps) {

  // Interactive artwork parallax

  function handlePointerMove(
    event: ReactPointerEvent<HTMLDivElement>
  ) {

    if (event.pointerType !== 'mouse') return

    const visual = event.currentTarget
    const bounds = visual.getBoundingClientRect()

    const x =
      ((event.clientX - bounds.left) / bounds.width - 0.5) * 2

    const y =
      ((event.clientY - bounds.top) / bounds.height - 0.5) * 2

    visual.style.setProperty('--art-x', `${x * 18}px`)
    visual.style.setProperty('--art-y', `${y * 18}px`)
  }


  // Reset artwork position

  function handlePointerLeave(
    event: ReactPointerEvent<HTMLDivElement>
  ) {

    event.currentTarget.style.setProperty('--art-x', '0px')
    event.currentTarget.style.setProperty('--art-y', '0px')
  }

  return (
    <div
      className={`page-container info-page event-page event-page--${event.id}`}
    >

      {/* Event-specific cinematic hero */}
      <section className="event-page-hero">

        <div className="event-page-introduction">

          <p className="info-eyebrow">
            TECHVENTURE 2027
          </p>

          <h1 className="info-title event-hero-title">
            {event.title}
          </h1>

          <p className="event-page-tagline">
            {event.tagline}
          </p>

          <p className="info-description">
            {event.description}
          </p>

          <Link
            to={event.registrationPath}
            className="glass-button info-action"
          >
            Register Free
            <ArrowUpRight size={18} aria-hidden="true" />
          </Link>

        </div>

        {/* Interactive event artwork */}
        <div
          className="event-page-visual"
          onPointerMove={handlePointerMove}
          onPointerLeave={handlePointerLeave}
          onPointerCancel={handlePointerLeave}
        >

          {/* Animated spatial rings */}
          <div className="event-art-orbit event-art-orbit-one" />
          <div className="event-art-orbit event-art-orbit-two" />

          {/* Parallax artwork layer */}
          <div className="event-artwork-layer">

            <img
              src={eventArtwork[event.id]}
              className="event-artwork"
              alt=""
              fetchPriority="high"
            />

          </div>

        </div>

      </section>

      {/* Key event information */}
      <section className="info-section">

        <h2 className="info-section-title">
          Event Overview
        </h2>

        <div className="event-overview-grid">

          <article className="info-panel event-overview-card">

            <UsersRound
              className="info-icon"
              size={28}
              aria-hidden="true"
            />

            <h3>Participation</h3>
            <p>{event.format}</p>

          </article>

          <article className="info-panel event-overview-card">

            <Ticket
              className="info-icon"
              size={28}
              aria-hidden="true"
            />

            <h3>Registration</h3>
            <p>Free Registration</p>

          </article>

          <article className="info-panel event-overview-card">

            <MapPin
              className="info-icon"
              size={28}
              aria-hidden="true"
            />

            <h3>Venue</h3>
            <p>Pimpri Chinchwad University, Pune</p>

          </article>

        </div>

      </section>

      {/* Event highlights */}
      <section className="info-section">

        <h2 className="info-section-title">
          What to Expect
        </h2>

        <div className="event-highlights-grid">

          {event.highlights.map((highlight) => (
            <article
              key={highlight}
              className="event-highlight"
            >

              <CheckCircle2
                size={24}
                strokeWidth={1.5}
                aria-hidden="true"
              />

              <span>{highlight}</span>

            </article>
          ))}

        </div>

      </section>

      {/* Participation guidelines */}
      <section className="info-section">

        <h2 className="info-section-title">
          Participation Guidelines
        </h2>

        <div className="info-panel">
          <p>{event.participation}</p>
        </div>

      </section>

      {/* Official event schedule */}
      <section className="info-section">

        <h2 className="info-section-title">
          Schedule & Rules
        </h2>

        <div className="info-panel">

          <CalendarDays
            className="info-icon"
            size={28}
            aria-hidden="true"
          />

          <h3>To Be Announced</h3>

          <p>
            The official schedule, detailed rules and
            event-specific guidelines will be published soon.
          </p>

        </div>

      </section>

      {/* Final registration panel */}
      <section className="event-registration-panel">

        <div>

          <h2>Ready to participate?</h2>

          <p>
            Register for {event.title} at TechVenture 2027.
          </p>

        </div>

        <Link
          to={event.registrationPath}
          className="glass-button"
        >
          Register Free
          <ArrowUpRight size={18} aria-hidden="true" />
        </Link>

      </section>

    </div>
  )
}

export default EventPage