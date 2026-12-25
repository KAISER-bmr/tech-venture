import { useState, useRef } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'

import {
  ArrowLeft,
  ArrowRight,
  Rocket,
  UserRound,
  UsersRound,
  Plus,
  Trash2,
} from 'lucide-react'

import ParticipantFields from '../components/ParticipantFields'

import {
  createEmptyParticipant,
  validateParticipant,
  MIN_STARTUP_TEAM_SIZE,
  MAX_STARTUP_TEAM_SIZE,
} from '../data/registration'

import type { Participant } from '../data/registration'
import { participantPayload, useRegistrationRequest, optionalText } from '../lib/registrationApi'

import '../styles/InfoPages.css'
import '../styles/RegistrationForm.css'
import '../styles/StartupRegistration.css'

type RegistrationMode = 'individual' | 'team'

interface TeamMember {
  id: number
  details: Participant
}

interface FormNotice {
  type: 'error' | 'info'
  message: string
}

function StartupRegistrationPage() {

  const [mode, setMode] =
    useState<RegistrationMode>('individual')

  const [startupName, setStartupName] = useState('')
  const [startupDescription, setStartupDescription] = useState('')
  const [teamName, setTeamName] = useState('')

  const [participant, setParticipant] = useState<Participant>(
    createEmptyParticipant
  )

  const [members, setMembers] = useState<TeamMember[]>(() => [
    {
      id: 1,
      details: createEmptyParticipant(),
    },
  ])

  const [notice, setNotice] = useState<FormNotice | null>(null)
  const [consent, setConsent] = useState(false)
  const { busy, submit } = useRegistrationRequest()

  const nextMemberId = useRef(2)
  const canAddMember = members.length + 1 < MAX_STARTUP_TEAM_SIZE


  // Add a team member
  function addMember() {
    if (!canAddMember) return

    const newMember: TeamMember = {
      id: nextMemberId.current++,
      details: createEmptyParticipant(),
    }

    setMembers((currentMembers) =>
      currentMembers.length + 1 < MAX_STARTUP_TEAM_SIZE
        ? [...currentMembers, newMember]
        : currentMembers
    )

    setNotice(null)
  }


  // Update team member information
  function updateMember(id: number, details: Participant) {

    setMembers((currentMembers) =>
      currentMembers.map((member) =>
        member.id === id
          ? { ...member, details }
          : member
      )
    )
  }


  // Remove a team member
  function removeMember(id: number) {

    setMembers((currentMembers) => {

      if (currentMembers.length <= 1) {
        return currentMembers
      }

      return currentMembers.filter(
        (member) => member.id !== id
      )
    })

    setNotice(null)
  }


  // Validate registration details
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {

    event.preventDefault()
    if (busy) return

    if (mode === 'team' && teamName.trim() === '') {

      setNotice({
        type: 'error',
        message: 'Please enter a valid team name.',
      })

      return
    }

    if (mode === 'team' &&
        (members.length + 1 < MIN_STARTUP_TEAM_SIZE || members.length + 1 > MAX_STARTUP_TEAM_SIZE)) {
      setNotice({ type: 'error', message: 'Startup teams must have 2–4 participants.' })
      return
    }

    const participants =
      mode === 'team'
        ? [
            participant,
            ...members.map((member) => member.details),
          ]
        : [participant]

    for (let index = 0; index < participants.length; index++) {

      const error = validateParticipant(participants[index])

      if (error) {

        const participantName =
          index === 0
            ? 'Primary Participant'
            : `Team Member ${index + 1}`

        setNotice({
          type: 'error',
          message: `${participantName}: ${error}`,
        })

        return
      }
    }

    if (!consent) {
      setNotice({ type: 'error', message: 'Please confirm your consent before submitting.' })
      return
    }

    try {
      setNotice(null)
      await submit('startup-conclave', {
        mode,
        team_name: mode === 'team' ? teamName.trim() : null,
        participant: participantPayload(participant),
        members: mode === 'team'
          ? members.map((member) => participantPayload(member.details))
          : [],
        startup_name: optionalText(startupName),
        startup_description: optionalText(startupDescription),
        consent,
      })
    } catch (error) {
      setNotice({
        type: 'error',
        message: error instanceof Error ? error.message : 'Registration failed. Please retry.',
      })
    }
  }

  return (
    <div className="page-container info-page">

      <Link to="/register" className="form-back-link">
        <ArrowLeft size={18} aria-hidden="true" />
        All Registrations
      </Link>

      {/* Registration heading */}
      <section className="info-hero registration-form-heading">

        <Rocket
          className="registration-heading-icon"
          size={38}
          strokeWidth={1.5}
          aria-hidden="true"
        />

        <h1 className="info-title">
          Startup Conclave <span>Registration.</span>
        </h1>

        <p className="info-description">
          Register as an individual or bring your team
          to TechVenture 2027.
        </p>

      </section>

      <div className="registration-form-container">

        <form
          className="registration-form"
          onSubmit={handleSubmit}
          aria-busy={busy}
          onChange={() => setNotice(null)}
        >

          {/* Registration type */}
          <fieldset className="form-panel" disabled={busy}>

            <legend>Registration Type</legend>

            <div className="form-mode-grid">

              <label className="form-mode-option">

                <input
                  type="radio"
                  name="registration-mode"
                  value="individual"
                  checked={mode === 'individual'}
                  onChange={() => setMode('individual')}
                />

                <UserRound size={24} aria-hidden="true" />

                <div className="form-mode-content">

                  <strong>Individual</strong>

                  <span>
                    Register as an individual participant.
                  </span>

                </div>

              </label>

              <label className="form-mode-option">

                <input
                  type="radio"
                  name="registration-mode"
                  value="team"
                  checked={mode === 'team'}
                  onChange={() => setMode('team')}
                />

                <UsersRound size={24} aria-hidden="true" />

                <div className="form-mode-content">

                  <strong>Team</strong>

                  <span>Register with a team of 2–4 participants.</span>

                </div>

              </label>

            </div>

          </fieldset>

          {/* Team details */}
          {mode === 'team' && (
            <fieldset className="form-panel" disabled={busy}>

              <legend>Team Information</legend>

              <div className="form-field">

                <label htmlFor="startup-team-name">
                  Team Name *
                </label>

                <input
                  id="startup-team-name"
                  name="startup-team-name"
                  type="text"
                  value={teamName}
                  placeholder="Enter your team name"
                  maxLength={100}
                  required
                  onChange={(event) =>
                    setTeamName(event.target.value)
                  }
                />

              </div>

            </fieldset>
          )}

          {/* Primary participant */}
          <fieldset className="form-panel" disabled={busy}>

            <legend>
              {mode === 'team'
                ? 'Team Leader'
                : 'Participant Information'}
            </legend>

            <ParticipantFields
              idPrefix="startup-participant"
              participant={participant}
              onChange={setParticipant}
            />

          </fieldset>

          {/* Additional team members */}
          {mode === 'team' && (
            <>

              {members.map((member, index) => (
                <fieldset
                  key={member.id}
                  className="form-panel"
                  disabled={busy}
                >

                  <legend>
                    Team Member {index + 2}
                  </legend>

                  {members.length > 1 && (
                    <div className="form-member-actions">

                      <button
                        type="button"
                        className="form-remove-button"
                        onClick={() => removeMember(member.id)}
                      >
                        <Trash2 size={16} aria-hidden="true" />
                        Remove Member
                      </button>

                    </div>
                  )}

                  <ParticipantFields
                    idPrefix={`startup-member-${member.id}`}
                    participant={member.details}
                    onChange={(details) =>
                      updateMember(member.id, details)
                    }
                  />

                </fieldset>
              ))}

              <button
                type="button"
                className="form-add-button"
                onClick={addMember}
              >
                <Plus size={20} aria-hidden="true" />
                {canAddMember ? 'Add Team Member' : 'Maximum Team Size Reached'}
              </button>

              <p className="form-note" aria-live="polite">
                Total participants: {members.length + 1}
              </p>

            </>
          )}

          {/* Optional startup information */}
          <fieldset className="form-panel" disabled={busy}>

            <legend>Startup / Idea Information</legend>

            <div className="form-grid">

              <div className="form-field form-field-full">

                <label htmlFor="startup-name">
                  Startup or Idea Name (Optional)
                </label>

                <input
                  id="startup-name"
                  name="startup-name"
                  type="text"
                  value={startupName}
                  placeholder="Enter your startup or idea name"
                  maxLength={150}
                  onChange={(event) =>
                    setStartupName(event.target.value)
                  }
                />

              </div>

              <div className="form-field form-field-full">

                <label htmlFor="startup-description">
                  Brief Description (Optional)
                </label>

                <textarea
                  id="startup-description"
                  name="startup-description"
                  value={startupDescription}
                  placeholder="Briefly describe your startup or business idea..."
                  rows={5}
                  maxLength={1500}
                  onChange={(event) =>
                    setStartupDescription(event.target.value)
                  }
                />

              </div>

            </div>

          </fieldset>

          <fieldset className="form-panel" disabled={busy}>
            <legend>Consent *</legend>
            <label>
              <input
                type="checkbox"
                checked={consent}
                required
                onChange={(event) => setConsent(event.target.checked)}
              />
              {' '}I confirm that I and every listed participant agree to share these details with the event organizers for registration and event communication.
            </label>
          </fieldset>

          {/* Registration feedback */}
          {notice && (
            <div
              className={`form-notice form-notice-${notice.type}`}
              role={notice.type === 'error' ? 'alert' : 'status'}
            >
              {notice.message}
            </div>
          )}

          <div className="form-actions">

            <span>Registration fee: Free</span>

            <button
              type="submit"
              className="glass-button form-submit-button"
              disabled={busy}
            >
              {busy ? 'Submitting…' : 'Submit Registration'}
              <ArrowRight size={18} aria-hidden="true" />
            </button>

          </div>

        </form>

      </div>

    </div>
  )
}

export default StartupRegistrationPage