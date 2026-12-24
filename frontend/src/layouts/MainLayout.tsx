import { useEffect, useRef, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'

import Navbar from '../components/Navbar'
import Footer from '../components/Footer'

import '../styles/SiteMotion.css'

function MainLayout() {

  const { pathname } = useLocation()

  const mainRef = useRef<HTMLElement>(null)

  const previousPath = useRef(pathname)

  const [motionPaused, setMotionPaused] = useState(false)


  // Reset scroll position and focus after navigation

  useEffect(() => {

    window.scrollTo({
      top: 0,
      left: 0,
      behavior: 'instant',
    })

    if (previousPath.current !== pathname) {

      mainRef.current?.focus({
        preventScroll: true,
      })

      previousPath.current = pathname
    }

  }, [pathname])

  return (
    <div
      className="app-shell"
      data-motion={motionPaused ? 'paused' : 'running'}
    >

      {/* Keyboard accessibility shortcut */}

      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      {/* Shared website navigation */}

      <Navbar />

      {/* Dynamic page content */}

      <main
        ref={mainRef}
        id="main-content"
        tabIndex={-1}
      >

        <div
          key={pathname}
          className={
            pathname === '/'
              ? 'layout-page'
              : 'layout-page layout-page-transition'
          }
        >

          <Outlet />

        </div>

      </main>

      {/* Shared footer and animation preference */}

      <Footer
        motionPaused={motionPaused}
        onToggleMotion={() =>
          setMotionPaused((current) => !current)
        }
      />

    </div>
  )
}

export default MainLayout