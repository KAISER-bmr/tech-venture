import pcuLogo from '../assets/pcu-logo.webp'

import '../styles/IntroScreen.css'

interface IntroScreenProps {
  isLeaving: boolean
}

function IntroScreen({ isLeaving }: IntroScreenProps) {
  return (
    <div
      className={`tv-intro-screen ${
        isLeaving ? 'tv-intro-exit' : ''
      }`}
      role="status"
      aria-label="Opening TechVenture 2027"
    >

      {/* Atmospheric background */}
      <div
        className="tv-intro-background"
        aria-hidden="true"
      />

      {/* Metallic orbital interface */}
      <div
        className="tv-intro-rings"
        aria-hidden="true"
      >
        <div className="tv-intro-ring ring-outer" />
        <div className="tv-intro-ring ring-middle" />
        <div className="tv-intro-ring ring-inner" />
      </div>

      {/* Main cinematic branding */}
      <div
        className="tv-intro-content"
        aria-hidden="true"
      >

        <div className="tv-intro-university">

          {/* Original university logo */}
          <img
            src={pcuLogo}
            alt=""
            className="tv-intro-logo"
          />

          <p className="tv-intro-university-name">
            Pimpri Chinchwad University
          </p>

          <span className="tv-intro-presents">
            Presents
          </span>

        </div>

        {/* Animated chrome event title */}
        <div className="tv-intro-title-wrapper">
          <h1 className="tv-intro-title">
            TECHVENTURE
          </h1>
        </div>

        <p className="tv-intro-year">
          2027
        </p>

        <p className="tv-intro-tagline">
          Where Innovation Meets Opportunity.
        </p>

        {/* Decorative cinematic light */}
        <div className="tv-intro-light">
          <span />
        </div>

      </div>
    </div>
  )
}

export default IntroScreen