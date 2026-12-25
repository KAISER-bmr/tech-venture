import { useState, useRef } from 'react'
import type { FormEvent, ChangeEvent } from 'react'
import { Link } from 'react-router-dom'

import {
  ArrowLeft,
  ArrowRight,
  UsersRound,
  UploadCloud,
  FileText,
  Trash2,
} from 'lucide-react'

import ParticipantFields from '../components/ParticipantFields'

import {
  createEmptyParticipant,
  validateParticipant,
  validateResume,
} from '../data/registration'

import type { Participant } from '../data/registration'
import { participantPayload, useRegistrationRequest } from '../lib/registrationApi'

import '../styles/InfoPages.css'
import '../styles/RegistrationForm.css'
import '../styles/JobFairRegistration.css'

interface FormNotice {
  type: 'error' | 'info'
  message: string
}

function JobFairRegistrationPage() {

  const [participant, setParticipant] = useState<Participant>(
    createEmptyParticipant
  )

  const [resume, setResume] = useState<File | null>(null)

  const [resumeError, setResumeError] =
    useState<string | null>(null)

  const [notice, setNotice] =
    useState<FormNotice | null>(null)
  const [consent, setConsent] = useState(false)
  const { busy, submit } = useRegistrationRequest()

  const resumeInput = useRef<HTMLInputElement>(null)


  // Validate selected resume
  function handleResumeChange(
    event: ChangeEvent<HTMLInputElement>
  ) {

    const selectedFile =
      event.currentTarget.files?.[0] ?? null

    setNotice(null)
    setResumeError(null)

    if (!selectedFile) {

      setResume(null)
      return
    }

    const error = validateResume(selectedFile)

    if (error) {

      setResume(null)
      setResumeError(error)

      event.currentTarget.value = ''

      return
    }

    setResume(selectedFile)
  }


  // Remove selected resume
  function removeResume() {

    setResume(null)
    setResumeError(null)
    setNotice(null)

    if (resumeInput.current) {
      resumeInput.current.value = ''
    }
  }


  // Format file size for display
  function formatFileSize(size: number): string {

    if (size < 1024 * 1024) {
      return `${Math.ceil(size / 1024)} KB`
    }

    return `${(size / (1024 * 1024)).toFixed(2)} MB`
  }


  // Validate registration details
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {

    event.preventDefault()
    if (busy) return

    const participantError = validateParticipant(
      participant,
      false
    )

    if (participantError) {

      setNotice({
        type: 'error',
        message: participantError,
      })

      return
    }

    if (resumeError) {

      setNotice({
        type: 'error',
        message: 'Please remove or replace the invalid resume.',
      })

      return
    }

    if (!consent) {
      setNotice({ type: 'error', message: 'Please confirm your consent before submitting.' })
      return
    }

    try {
      setNotice(null)
      await submit('job-fair', {
        participant: participantPayload(participant),
        consent,
      }, resume)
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

        <UsersRound
          className="registration-heading-icon"
          size={38}
          strokeWidth={1.5}
          aria-hidden="true"
        />

        <h1 className="info-title">
          Job Fair <span>Registration.</span>
        </h1>

        <p className="info-description">
          Register individually and explore career
          opportunities at TechVenture 2027.
        </p>

      </section>

      <div className="registration-form-container">

        <form
          className="registration-form"
          onSubmit={handleSubmit}
          aria-busy={busy}
          onChange={() => setNotice(null)}
        >

          {/* Participant details */}
          <fieldset className="form-panel" disabled={busy}>

            <legend>Participant Information</legend>

            <ParticipantFields
              idPrefix="job-fair-participant"
              participant={participant}
              onChange={setParticipant}
              requireOrganization={false}
            />

          </fieldset>

          {/* Resume upload section */}
          <fieldset className="form-panel" disabled={busy}>

            <legend>Resume</legend>

            <div className="form-field">

              <label htmlFor="job-resume">
                Resume (Optional)
              </label>

              <div className="resume-upload-panel">

                <UploadCloud
                  className="resume-upload-icon"
                  size={48}
                  strokeWidth={1.3}
                  aria-hidden="true"
                />

                <p className="resume-upload-title">
                  Select your resume
                </p>

                <p
                  id="resume-help"
                  className="resume-upload-description"
                >
                  PDF files only. Maximum file size: 5 MB.
                </p>

                <input
                  ref={resumeInput}
                  id="job-resume"
                  name="resume"
                  type="file"
                  accept=".pdf,application/pdf"
                  aria-describedby="resume-help"
                  aria-invalid={Boolean(resumeError)}
                  onChange={handleResumeChange}
                />

              </div>

            </div>

            {/* Selected resume preview */}
            {resume && (
              <div className="resume-file-preview">

                <FileText
                  className="resume-file-icon"
                  size={24}
                  aria-hidden="true"
                />

                <div className="resume-file-details">

                  <strong>{resume.name}</strong>

                  <span>
                    {formatFileSize(resume.size)}
                  </span>

                </div>

                <button
                  type="button"
                  className="form-remove-button"
                  onClick={removeResume}
                >
                  <Trash2 size={16} aria-hidden="true" />
                  Remove
                </button>

              </div>
            )}

            {/* Resume validation error */}
            {resumeError && (
              <div className="resume-error-container">

                <p className="resume-error" role="alert">
                  {resumeError}
                </p>

                <button
                  type="button"
                  className="form-remove-button"
                  onClick={removeResume}
                >
                  Clear Selection
                </button>

              </div>
            )}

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
              {' '}I agree to share my details and any selected resume with the event organizers for registration, event communication and recruitment review.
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

export default JobFairRegistrationPage