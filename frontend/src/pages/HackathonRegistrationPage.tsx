import { useState, useRef } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'

import {
  ArrowLeft,
  ArrowRight,
  Plus,
  Trash2,
  UsersRound,
  CodeXml,
} from 'lucide-react'

import ParticipantFields from '../components/ParticipantFields'

import {
  createEmptyParticipant,
  validateParticipant,
  MAX_HACKATHON_TEAM_SIZE,
} from '../data/registration'

import type { Participant } from '../data/registration'

import '../styles/InfoPages.css'
import '../styles/RegistrationForm.css'

interface TeamMember {
  id: number
  details: Participant
}

interface FormNotice {
  type: 'error' | 'info'
  message: string
}

function HackathonRegistrationPage() {

  const [teamName, setTeamName] = useState('')

  const [leader, setLeader] = useState<Participant>(
    createEmptyParticipant
  )

  const [members, setMembers] = useState<TeamMember[]>([])

  const [notice, setNotice] = useState<FormNotice | null>(null)

  const nextMemberId = useRef(1)

  // Team size includes the team leader
  const teamSize = members.length + 1

  const canAddMember =
    teamSize < MAX_HACKATHON_TEAM_SIZE


  // Add a team member
  function addMember() {

    if (!canAddMember) return

    const newMember: TeamMember = {
      id: nextMemberId.current++,
      details: createEmptyParticipant(),
    }

    setMembers((currentMembers) => {

      if (
        currentMembers.length >=
        MAX_HACKATHON_TEAM_SIZE - 1
      ) {
        return currentMembers
      }

      return [...currentMembers, newMember]
    })

    setNotice(null)
  }


  // Update team member details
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

    setMembers((currentMembers) =>
      currentMembers.filter((member) => member.id !== id)
    )

    setNotice(null)
  }


  // Validate registration details
  function handleSubmit(event: FormEvent<HTMLFormElement>) {

    event.preventDefault()

    if (teamName.trim() === '') {

      setNotice({
        type: 'error',
        message: 'Please enter a valid team name.',
      })

      return
    }

    const participants = [
      leader,
      ...members.map((member) => member.details),
    ]

    for (let index = 0; index < participants.length; index++) {

      const error = validateParticipant(participants[index])

      if (error) {

        const participantName =
          index === 0
            ? 'Team Leader'
            : `Team Member ${index + 1}`

        setNotice({
          type: 'error',
          message: `${participantName}: ${error}`,
        })

        return
      }
    }

    setNotice({
      type: 'info',
      message: 'Details validated. No registration has been submitted.',
    })
  }

  return (
    <div className="page-container info-page">

      <Link to="/register" className="form-back-link">
        <ArrowLeft size={18} aria-hidden="true" />
        All Registrations
      </Link>

      {/* Registration heading */}
      <section className="info-hero registration-form-heading">

        <CodeXml
          className="registration-heading-icon"
          size={38}
          strokeWidth={1.5}
          aria-hidden="true"
        />

        <h1 className="info-title">
          Hackathon <span>Registration.</span>
        </h1>

        <p className="info-description">
          Register your team for the 36-Hour Hackathon
          at TechVenture 2027.
        </p>

      </section>

      <div className="registration-form-container">

        {/* Team size information */}
        <div className="form-team-summary">

          <UsersRound size={24} aria-hidden="true" />

          <div>

            <strong>Team Registration</strong>

            <p>
              Maximum 4 participants, including the leader.
            </p>

          </div>

          <span className="team-size-count" aria-live="polite">
            {teamSize}/{MAX_HACKATHON_TEAM_SIZE}
          </span>

        </div>

        <form
          className="registration-form"
          onSubmit={handleSubmit}
          onChange={() => setNotice(null)}
        >

          {/* Team information */}
          <fieldset className="form-panel">

            <legend>Team Information</legend>

            <div className="form-field">

              <label htmlFor="team-name">
                Team Name *
              </label>

              <input
                id="team-name"
                name="team-name"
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

          {/* Team leader */}
          <fieldset className="form-panel">

            <legend>Team Leader</legend>

            <ParticipantFields
              idPrefix="leader"
              participant={leader}
              onChange={setLeader}
            />

          </fieldset>

          {/* Additional team members */}
          {members.map((member, index) => (
            <fieldset
              key={member.id}
              className="form-panel"
            >

              <legend>
                Team Member {index + 2}
              </legend>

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

              <ParticipantFields
                idPrefix={`member-${member.id}`}
                participant={member.details}
                onChange={(details) =>
                  updateMember(member.id, details)
                }
              />

            </fieldset>
          ))}

          {/* Add team member */}
          <button
            type="button"
            className="form-add-button"
            onClick={addMember}
            disabled={!canAddMember}
          >

            <Plus size={20} aria-hidden="true" />

            {canAddMember
              ? 'Add Team Member'
              : 'Maximum Team Size Reached'}

          </button>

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
            >
              Validate Details
              <ArrowRight size={18} aria-hidden="true" />
            </button>

          </div>

        </form>

      </div>

    </div>
  )
}

export default HackathonRegistrationPage