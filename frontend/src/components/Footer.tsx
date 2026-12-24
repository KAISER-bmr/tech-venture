import { Link } from 'react-router-dom'

import {
  MapPin,
  ArrowUpRight,
  Pause,
} from 'lucide-react'

import pcuLogo from '../assets/pcu-logo.webp'

import { events } from '../data/events'

import '../styles/Footer.css'

interface FooterProps {
  motionPaused: boolean
  onToggleMotion: () => void
}


// Shared website navigation links

const quickLinks = [
  { label: 'About TechVenture', path: '/about' },
  { label: 'Sponsors', path: '/sponsors' },
  { label: 'Registration', path: '/register' },
]

function Footer({
  motionPaused,
  onToggleMotion,
}: FooterProps) {

  return (
    <footer className="site-footer">

      <div className="page-container">

        <div className="footer-grid">

          {/* University and event branding */}

          <div className="footer-brand-column">

            <Link to="/" className="footer-brand">

              <img
                src={pcuLogo}
                alt="Pimpri Chinchwad University logo"
                loading="lazy"
              />

              <div>

                <span className="footer-university">
                  PCU's
                </span>

                <span className="footer-brand-title">
                  TECHVENTURE 2027
                </span>

              </div>

            </Link>

            <p className="footer-tagline">
              Where Innovation Meets Opportunity.
            </p>

            <div className="footer-location">

              <MapPin size={18} aria-hidden="true" />

              <span>
                Pimpri Chinchwad University, Pune
              </span>

            </div>

          </div>

          {/* Event navigation */}

          <div className="footer-column">

            <h2>Events</h2>

            {events.map((event) => (
              <Link
                key={event.id}
                to={event.path}
              >
                {event.title}
              </Link>
            ))}

          </div>

          {/* Quick navigation */}

          <div className="footer-column">

            <h2>Quick Links</h2>

            {quickLinks.map((link) => (
              <Link
                key={link.path}
                to={link.path}
              >
                {link.label}
              </Link>
            ))}

          </div>

          {/* Contact and support */}

          <div className="footer-column">

            <h2>Contact & Support</h2>

            <Link to="/faqs">
              Frequently Asked Questions
            </Link>

            <p className="footer-contact">
              Official contact details will be announced soon.
            </p>

            <Link
              to="/register"
              className="footer-register-link"
            >

              Register Free

              <ArrowUpRight
                size={15}
                aria-hidden="true"
              />

            </Link>

          </div>

        </div>

        {/* Bottom footer */}

        <div className="footer-bottom">

          <p>
            © {new Date().getFullYear()} TechVenture.
          </p>

          <button
            type="button"
            className="footer-motion-toggle"
            aria-pressed={motionPaused}
            onClick={onToggleMotion}
          >

            <Pause size={15} aria-hidden="true" />

            Pause animations

          </button>

          <p>
            An event by Pimpri Chinchwad University.
          </p>

        </div>

      </div>

    </footer>
  )
}

export default Footer