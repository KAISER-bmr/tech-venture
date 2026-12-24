import type { PointerEvent as ReactPointerEvent } from 'react'
import { Link } from 'react-router-dom'

import pcuLogo from '../assets/pcu-logo.webp'
import aiHero from '../assets/ai-hero.webp'

import '../styles/Hero.css'
import '../styles/HeroAnimations.css'
import '../styles/HeroEntrance.css'

function Hero() {

  // Interactive desktop parallax effect
  function handlePointerMove(
    event: ReactPointerEvent<HTMLDivElement>
  ) {
    if (event.pointerType !== 'mouse') return

    const visual = event.currentTarget
    const bounds = visual.getBoundingClientRect()

    const movement = 14

    const x =
      ((event.clientX - bounds.left) / bounds.width - 0.5) * 2

    const y =
      ((event.clientY - bounds.top) / bounds.height - 0.5) * 2

    visual.style.setProperty('--hero-x', `${x * movement}px`)
    visual.style.setProperty('--hero-y', `${y * movement}px`)
  }

  // Reset parallax when the pointer leaves
  function handlePointerLeave(
    event: ReactPointerEvent<HTMLDivElement>
  ) {
    event.currentTarget.style.setProperty('--hero-x', '0px')
    event.currentTarget.style.setProperty('--hero-y', '0px')
  }

  return (
    <section className="hero-section">
      <div className="page-container hero-container">

        {/* Event identity */}
        <div className="hero-content">

          {/* Official PCU branding */}
          <div className="hero-university">

            <img
              src={pcuLogo}
              alt="Pimpri Chinchwad University logo"
              className="hero-university-logo"
            />

            <div className="hero-university-copy">

              <span className="hero-university-name">
                Pimpri Chinchwad University
              </span>

              <span className="hero-university-presents">
                Presents
              </span>

            </div>
          </div>

          {/* Main event title */}
          <h1 className="hero-title">
            TECH<span>VENTURE</span>
          </h1>

          <p className="hero-year">
            2027
          </p>

          <h2 className="hero-tagline">
            Where Innovation Meets Opportunity.
          </h2>

          <p className="hero-description">
            Three days. Three opportunities. One future.
          </p>

          {/* Event actions */}
          <div className="hero-actions">

            <a
              href="#events"
              className="glass-button"
            >
              Explore Events
            </a>

            <Link
              to="/register"
              className="glass-button"
            >
              Register Free
            </Link>

          </div>
        </div>

        {/* Interactive AI character */}
        <div
          className="hero-visual"
          onPointerMove={handlePointerMove}
          onPointerLeave={handlePointerLeave}
          onPointerCancel={handlePointerLeave}
        >

          {/* Animated atomic rings */}
          <div
            className="orbit-system"
            aria-hidden="true"
          >
            <div className="orbit orbit-one" />
            <div className="orbit orbit-two" />
            <div className="orbit orbit-three" />
          </div>

          {/* Chrome AI artwork */}
          <div className="hero-character">
            <img
              src={aiHero}
              alt="Futuristic chrome AI android"
              fetchPriority="high"
            />
          </div>

          {/* Hackathon widget */}
          <Link
            to="/hackathon"
            className="orbit-widget widget-build"
          >
            <span className="widget-title">
              BUILD
            </span>

            <span className="widget-description">
              36-Hour Hackathon
            </span>
          </Link>

          {/* Job Fair widget */}
          <Link
            to="/job-fair"
            className="orbit-widget widget-connect"
          >
            <span className="widget-title">
              CONNECT
            </span>

            <span className="widget-description">
              Job Fair
            </span>
          </Link>

          {/* Startup Conclave widget */}
          <Link
            to="/startup-conclave"
            className="orbit-widget widget-create"
          >
            <span className="widget-title">
              CREATE
            </span>

            <span className="widget-description">
              Startup Conclave
            </span>
          </Link>

        </div>
      </div>
    </section>
  )
}

export default Hero