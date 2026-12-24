// Centralized event information

export type EventId =
  | 'startup-conclave'
  | 'hackathon'
  | 'job-fair'

export interface EventDetails {
  id: EventId
  title: string
  tagline: string
  description: string
  format: string
  participation: string
  highlights: string[]
  path: string
  registrationPath: string
}

export const events: EventDetails[] = [

  // Startup Conclave
  {
    id: 'startup-conclave',

    title: 'Startup Conclave',
    tagline: 'Pitch. Partner. Scale.',

    description:
      'Explore entrepreneurship, present innovative ideas and connect with the startup ecosystem.',

    format: 'Individual or Team',

    participation:
      'Participants can register individually or as a startup team.',

    highlights: [
      'Present innovative startup ideas',
      'Explore entrepreneurial opportunities',
      'Connect with fellow innovators',
      'Build professional relationships',
    ],

    path: '/startup-conclave',
    registrationPath: '/register/startup-conclave',
  },

  // Hackathon
  {
    id: 'hackathon',

    title: '36h Hackathon',
    tagline: 'Build. Solve. Innovate.',

    description:
      'A 36-hour technology challenge where innovators collaborate to solve problems and develop meaningful solutions.',

    format: 'Teams of up to 4',

    participation:
      'Each team can include a maximum of four participants, including the team leader.',

    highlights: [
      '36 hours of innovation',
      'Collaborative problem-solving',
      'Prototype development',
      'Technology-driven solutions',
    ],

    path: '/hackathon',
    registrationPath: '/register/hackathon',
  },

  // Job Fair
  {
    id: 'job-fair',

    title: 'Job Fair',
    tagline: 'Meet. Hire. Grow.',

    description:
      'Explore career opportunities, connect with potential employers and take the next step in your professional journey.',

    format: 'Individual Registration',

    participation:
      'Participants can register individually and upload their resumes through the registration form.',

    highlights: [
      'Explore career opportunities',
      'Connect with potential employers',
      'Professional networking',
      'Present your skills and experience',
    ],

    path: '/job-fair',
    registrationPath: '/register/job-fair',
  },
]