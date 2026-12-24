import {
  CalendarDays,
  CodeXml,
  Layers3,
  UsersRound,
} from 'lucide-react'

import '../styles/EventStats.css'

// Centralized event statistics for easy future updates
const eventStats = [
  {
    icon: CalendarDays,
    label: '3 Days',
  },
  {
    icon: CodeXml,
    label: '36h Hackathon',
  },
  {
    icon: Layers3,
    label: '3 Events',
  },
  {
    icon: UsersRound,
    label: 'Free Registration',
  },
]

function EventStats() {
  return (
    <section
      className="page-container event-stats-section"
      aria-label="Event at a glance"
    >

      <ul className="event-stats-list">

        {eventStats.map((stat) => {
          const Icon = stat.icon

          return (
            <li key={stat.label} className="event-stat">

              <Icon
                className="stat-icon"
                size={28}
                strokeWidth={1.5}
                aria-hidden="true"
              />

              <span className="stat-label">
                {stat.label}
              </span>

            </li>
          )
        })}

      </ul>

    </section>
  )
}

export default EventStats