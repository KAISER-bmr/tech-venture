import { Link } from 'react-router-dom'
import type { PointerEvent as ReactPointerEvent } from 'react'

import {
  Rocket,
  CodeXml,
  UsersRound,
  ArrowUpRight,
} from 'lucide-react'

import type { LucideIcon } from 'lucide-react'

import startupHero from '../assets/startup-hero.webp'
import hackathonHero from '../assets/hackathon-hero.webp'
import jobFairHero from '../assets/job-fair-hero.webp'

import { events } from '../data/events'
import type { EventId } from '../data/events'

import '../styles/EventCards.css'


// Individual visual identity for each event

interface EventVisual {
  icon: LucideIcon
  artwork: string
}

const eventVisuals: Record<EventId, EventVisual> = {
  'startup-conclave': {
    icon: Rocket,
    artwork: startupHero,
  },
  'hackathon': {
    icon: CodeXml,
    artwork: hackathonHero,
  },
  'job-fair': {
    icon: UsersRound,
    artwork: jobFairHero,
  },
}

function EventCards() {

  // Calculate card tilt and reflection position

  function handlePointerMove(
    event: ReactPointerEvent<HTMLDivElement>
  ) {

    if (event.pointerType !== 'mouse') return

    if (
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return
    }

    const card = event.currentTarget
    const bounds = card.getBoundingClientRect()

    const x = Math.min(
      1,
      Math.max(0, (event.clientX - bounds.left) / bounds.width)
    )

    const y = Math.min(
      1,
      Math.max(0, (event.clientY - bounds.top) / bounds.height)
    )

    // Maximum tilt is six degrees in either direction

    const rotateX = (0.5 - y) * 12
    const rotateY = (x - 0.5) * 12

    card.style.setProperty('--tilt-x', `${rotateX}deg`)
    card.style.setProperty('--tilt-y', `${rotateY}deg`)

    card.style.setProperty('--pointer-x', `${x * 100}%`)
    card.style.setProperty('--pointer-y', `${y * 100}%`)
  }


  // Reset card when the cursor leaves

  function handlePointerLeave(
    event: ReactPointerEvent<HTMLDivElement>
  ) {

    const card = event.currentTarget

    card.style.setProperty('--tilt-x', '0deg')
    card.style.setProperty('--tilt-y', '0deg')

    card.style.setProperty('--pointer-x', '50%')
    card.style.setProperty('--pointer-y', '50%')
  }

  return (
    <section
      id="events"
      className="page-container event-cards-section"
      aria-label="TechVenture events"
    >

      <div className="event-cards-grid">

        {events.map((event) => {

          const visual = eventVisuals[event.id]
          const Icon = visual.icon

          return (
            <div
              key={event.id}
              className="event-card-slot"
              onPointerMove={handlePointerMove}
              onPointerLeave={handlePointerLeave}
              onPointerCancel={handlePointerLeave}
            >

              <Link
                to={event.path}
                className={`event-card event-card--${event.id}`}
              >

                {/* Individual cinematic artwork */}

                <img
                  src={visual.artwork}
                  className="event-card-artwork"
                  alt=""
                  loading="lazy"
                  decoding="async"
                />

                {/* Card content */}

                <div className="event-card-content">

                  <div className="event-card-icon">

                    <Icon
                      size={24}
                      strokeWidth={1.5}
                      aria-hidden="true"
                    />

                  </div>

                  <h2 className="event-card-title">
                    {event.title}
                  </h2>

                  <p className="event-card-tagline">
                    {event.tagline}
                  </p>

                  <span className="event-card-link">

                    Explore Event

                    <ArrowUpRight
                      size={18}
                      aria-hidden="true"
                    />

                  </span>

                </div>

              </Link>

            </div>
          )
        })}

      </div>

    </section>
  )
}

export default EventCards