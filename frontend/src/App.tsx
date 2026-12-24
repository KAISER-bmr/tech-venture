import { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'

import MainLayout from './layouts/MainLayout'
import IntroScreen from './components/IntroScreen'

import HomePage from './pages/HomePage'
import AboutPage from './pages/AboutPage'
import EventPage from './pages/EventPage'
import SponsorsPage from './pages/SponsorsPage'
import FAQPage from './pages/FAQPage'
import RegisterPage from './pages/RegisterPage'
import HackathonRegistrationPage from './pages/HackathonRegistrationPage'
import StartupRegistrationPage from './pages/StartupRegistrationPage'
import JobFairRegistrationPage from './pages/JobFairRegistrationPage'
import RegistrationSuccessPage from './pages/RegistrationSuccessPage'
import NotFoundPage from './pages/NotFoundPage'

import { events } from './data/events'

import './App.css'
import './styles/PremiumTheme.css'
import './styles/FinalResponsive.css'

// Introduction settings
const INTRO_DURATION = 2200
const REVEAL_DURATION = 1100

const INTRO_STORAGE_KEY = 'techventure-intro-v2'

type IntroStage = 'cover' | 'reveal' | 'done'

// Determine whether the cinematic introduction should play.
function getInitialIntroStage(): IntroStage {
  const prefersReducedMotion = window.matchMedia(
    '(prefers-reduced-motion: reduce)'
  ).matches

  if (prefersReducedMotion) {
    return 'done'
  }

  try {
    const introSeen = sessionStorage.getItem(
      INTRO_STORAGE_KEY
    )

    return introSeen === 'true' ? 'done' : 'cover'
  } catch {
    return 'cover'
  }
}

function App() {
  const [introStage, setIntroStage] =
    useState<IntroStage>(getInitialIntroStage)

  // Control the complete loading-to-homepage transition.
  useEffect(() => {
    if (introStage === 'done') return

    const timer = window.setTimeout(() => {
      if (introStage === 'cover') {
        setIntroStage('reveal')
        return
      }

      setIntroStage('done')

      try {
        sessionStorage.setItem(
          INTRO_STORAGE_KEY,
          'true'
        )
      } catch {
        // The website remains functional if storage is unavailable.
      }
    }, introStage === 'cover'
      ? INTRO_DURATION
      : REVEAL_DURATION
    )

    return () => {
      window.clearTimeout(timer)
    }
  }, [introStage])

  return (
    <>
      {/* Cinematic brand introduction */}
      {introStage !== 'done' && (
        <IntroScreen
          isLeaving={introStage === 'reveal'}
        />
      )}

      {/* Main website */}
      <div
        className="tv-app-content"
        data-intro-stage={introStage}
        inert={introStage !== 'done'}
      >
        <BrowserRouter>
          <Routes>

            {/* Shared website layout */}
            <Route
              path="/"
              element={<MainLayout />}
            >

              {/* Homepage */}
              <Route
                index
                element={<HomePage />}
              />

              {/* About the event */}
              <Route
                path="about"
                element={<AboutPage />}
              />

              {/* Individual event pages */}
              {events.map((event) => (
                <Route
                  key={event.id}
                  path={event.path.slice(1)}
                  element={<EventPage event={event} />}
                />
              ))}

              {/* Sponsors and FAQs */}
              <Route
                path="sponsors"
                element={<SponsorsPage />}
              />

              <Route
                path="faqs"
                element={<FAQPage />}
              />

              {/* Registration selection */}
              <Route
                path="register"
                element={<RegisterPage />}
              />

              {/* Individual registration forms */}
              <Route
                path="register/hackathon"
                element={<HackathonRegistrationPage />}
              />

              <Route
                path="register/startup-conclave"
                element={<StartupRegistrationPage />}
              />

              <Route
                path="register/job-fair"
                element={<JobFairRegistrationPage />}
              />

              {/* Registration confirmation */}
              <Route
                path="registration-success"
                element={<RegistrationSuccessPage />}
              />

              {/* Unknown routes */}
              <Route
                path="*"
                element={<NotFoundPage />}
              />

            </Route>
          </Routes>
        </BrowserRouter>
      </div>
    </>
  )
}

export default App