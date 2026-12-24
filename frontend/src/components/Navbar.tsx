import {
  useState,
  useRef,
  useCallback,
  useLayoutEffect,
} from 'react'

import {
  Link,
  NavLink,
  useLocation,
} from 'react-router-dom'

import { Menu, X, ArrowUpRight } from 'lucide-react'

import '../styles/Navbar.css'


// Primary website navigation

const navigationLinks = [
  { label: 'About', path: '/about' },
  { label: 'Hackathon', path: '/hackathon' },
  { label: 'Startup Conclave', path: '/startup-conclave' },
  { label: 'Job Fair', path: '/job-fair' },
  { label: 'Sponsors', path: '/sponsors' },
  { label: 'FAQs', path: '/faqs' },
]

function Navbar() {

  const [isMenuOpen, setIsMenuOpen] = useState(false)

  const { pathname } = useLocation()

  const navigationRef = useRef<HTMLDivElement>(null)

  const menuButtonRef = useRef<HTMLButtonElement>(null)

  const hoveredLink = useRef<HTMLAnchorElement | null>(null)

  const focusedLink = useRef<HTMLAnchorElement | null>(null)


  // Position the animated indicator beneath a navigation link

  const moveIndicator = useCallback(
    (target: HTMLAnchorElement | null) => {

      const navigation = navigationRef.current

      if (!navigation) return

      if (!target || navigation.clientWidth === 0) {

        navigation.style.setProperty(
          '--indicator-opacity',
          '0'
        )

        return
      }

      const navigationBounds =
        navigation.getBoundingClientRect()

      const targetBounds =
        target.getBoundingClientRect()

      const position =
        targetBounds.left - navigationBounds.left

      navigation.style.setProperty(
        '--indicator-x',
        `${position}px`
      )

      navigation.style.setProperty(
        '--indicator-width',
        `${targetBounds.width}px`
      )

      navigation.style.setProperty(
        '--indicator-opacity',
        '1'
      )
    },
    []
  )


  // Return the indicator to the active navigation link

  const restoreIndicator = useCallback(() => {

    const activeLink =
      navigationRef.current?.querySelector<HTMLAnchorElement>(
        'a[aria-current="page"]'
      )

    moveIndicator(
      focusedLink.current ??
      hoveredLink.current ??
      activeLink ??
      null
    )

  }, [moveIndicator])


  // Update indicator after navigation or screen resizing

  useLayoutEffect(() => {

    restoreIndicator()

    const navigation = navigationRef.current

    if (!navigation) return

    const observer = new ResizeObserver(() => {
      restoreIndicator()
    })

    observer.observe(navigation)

    navigation.querySelectorAll('a').forEach((link) => {
      observer.observe(link)
    })

    return () => observer.disconnect()

  }, [pathname, restoreIndicator])

  return (
    <header
      className="site-header"
      onKeyDown={(event) => {

        if (event.key === 'Escape' && isMenuOpen) {

          setIsMenuOpen(false)

          menuButtonRef.current?.focus()
        }
      }}
    >

      <div className="page-container navbar">

        {/* Metallic TechVenture wordmark */}

        <Link
          to="/"
          className="navbar-brand"
          onClick={() => setIsMenuOpen(false)}
        >
          TECHVENTURE
        </Link>

        {/* Responsive navigation toggle */}

        <button
          ref={menuButtonRef}
          type="button"
          className="mobile-menu-toggle"
          aria-label={isMenuOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={isMenuOpen}
          aria-controls="primary-navigation"
          onClick={() => setIsMenuOpen((current) => !current)}
        >
          {isMenuOpen
            ? <X size={24} aria-hidden="true" />
            : <Menu size={24} aria-hidden="true" />}
        </button>

        {/* Main navigation */}

        <nav
          id="primary-navigation"
          className={`navbar-links ${isMenuOpen ? 'is-open' : ''}`}
          aria-label="Main navigation"
        >

          <div
            ref={navigationRef}
            className="navbar-link-group"
            onPointerLeave={() => {

              hoveredLink.current = null

              restoreIndicator()
            }}
          >

            {navigationLinks.map((link) => (
              <NavLink
                key={link.path}
                to={link.path}
                className={({ isActive }) =>
                  `navbar-link ${isActive ? 'active' : ''}`
                }
                onPointerEnter={(event) => {

                  if (event.pointerType !== 'mouse') return

                  hoveredLink.current = event.currentTarget

                  moveIndicator(event.currentTarget)
                }}
                onFocus={(event) => {

                  focusedLink.current = event.currentTarget

                  moveIndicator(event.currentTarget)
                }}
                onBlur={() => {

                  focusedLink.current = null

                  restoreIndicator()
                }}
                onClick={() => setIsMenuOpen(false)}
              >

                {link.label}

              </NavLink>
            ))}

            {/* Sliding metallic indicator */}

            <span
              className="navbar-indicator"
              aria-hidden="true"
            />

          </div>

          {/* Registration action */}

          <Link
            to="/register"
            className="navbar-register"
            onClick={() => setIsMenuOpen(false)}
          >

            Register

            <ArrowUpRight
              size={16}
              aria-hidden="true"
            />

          </Link>

        </nav>

      </div>

    </header>
  )
}

export default Navbar