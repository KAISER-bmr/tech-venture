import Hero from '../components/Hero'
import EventStats from '../components/EventStats'
import EventCards from '../components/EventCards'
import AboutPreview from '../components/AboutPreview'

function HomePage() {
  return (
    <>

      {/* Cinematic interactive AI hero */}
      <Hero />

      {/* Key event statistics */}
      <EventStats />

      {/* Three flagship events */}
      <EventCards />

      {/* Introduction to TechVenture */}
      <AboutPreview />

    </>
  )
}

export default HomePage