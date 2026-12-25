import { Link, useLocation } from 'react-router-dom'

import {
  CircleCheck,
  ClipboardList,
  ArrowRight,
  House,
} from 'lucide-react'

import { events } from '../data/events'
import type { EventId } from '../data/events'

import '../styles/InfoPages.css'
import '../styles/RegistrationConfirmation.css'

interface RegistrationConfirmation {
  registrationId: string
  eventId: EventId
  lookupToken: string
}


// Validate registration confirmation information
function isRegistrationConfirmation(
  value: unknown
): value is RegistrationConfirmation {

  if (typeof value !== 'object' || value === null) {
    return false
  }

  if (
    !('registrationId' in value) ||
    !('eventId' in value) ||
    !('lookupToken' in value)
  ) {
    return false
  }

  return (
    typeof value.registrationId === 'string' &&
    value.registrationId.trim() !== '' &&
    typeof value.lookupToken === 'string' &&
    value.lookupToken.trim() !== '' &&
    events.some((event) => event.id === value.eventId)
  )
}

function RegistrationSuccessPage() {

  const location = useLocation()

  const confirmation: unknown = location.state

  if (!isRegistrationConfirmation(confirmation)) {

    return (
      <div className="page-container info-page">

        <section className="confirmation-panel">

          <div className="confirmation-icon">

            <ClipboardList
              size={54}
              strokeWidth={1.5}
              aria-hidden="true"
            />

          </div>

          <h1>No Confirmed Registration</h1>

          <p>
            Your confirmation will appear here after
            completing your registration.
          </p>

          <Link
            to="/register"
            className="glass-button confirmation-button"
          >
            View Registrations
            <ArrowRight size={18} aria-hidden="true" />
          </Link>

        </section>

      </div>
    )
  }

  const registeredEvent = events.find(
    (event) => event.id === confirmation.eventId
  )

  return (
    <div className="page-container info-page">

      <section className="confirmation-panel">

        <div className="confirmation-icon confirmation-icon-success">

          <CircleCheck
            size={64}
            strokeWidth={1.5}
            aria-hidden="true"
          />

        </div>

        <h1>Registration Successful!</h1>

        <p>
          Your registration for {registeredEvent?.title}
          {' '}at TechVenture 2027 has been received.
        </p>

        <div className="confirmation-reference">

          <span>Registration ID</span>

          <strong>
            {confirmation.registrationId}
          </strong>

        </div>

        <p className="confirmation-note">
          Keep your registration ID and private status token for future reference. This confirms receipt, not approval.
        </p>

        <details className="confirmation-reference">
          <summary>Show private status token</summary>
          <strong style={{ overflowWrap: 'anywhere' }}>
            {confirmation.lookupToken}
          </strong>
          <p>Keep this token private. It is used to check your registration status.</p>
        </details>

        <div className="confirmation-actions">

          <Link
            to="/"
            className="glass-button confirmation-button"
          >
            <House size={18} aria-hidden="true" />
            Back to Homepage
          </Link>

          <Link
            to="/register"
            className="glass-button confirmation-button"
          >
            Explore Other Events
            <ArrowRight size={18} aria-hidden="true" />
          </Link>

        </div>

      </section>

    </div>
  )
}

export default RegistrationSuccessPage