import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Participant } from '../data/registration'

type EventId = 'hackathon' | 'startup-conclave' | 'job-fair'

export interface ParticipantPayload {
  full_name: string
  email: string
  phone: string
  organization_type: string | null
  organization_name: string | null
}

export function participantPayload(participant: Participant): ParticipantPayload {
  return {
    full_name: participant.fullName.trim(),
    email: participant.email.trim().toLowerCase(),
    phone: participant.phone.trim(),
    organization_type: participant.organizationType.trim() || null,
    organization_name: participant.organizationName.trim() || null,
  }
}

export function optionalText(value: string): string | null {
  return value.trim() || null
}

interface Receipt {
  registration_id: string
  lookup_token: string
  resume_received: boolean
}

const eventPath: Record<EventId, string> = {
  hackathon: '/api/v2/registrations/hackathon',
  'startup-conclave': '/api/v2/registrations/startup',
  'job-fair': '/api/v2/registrations/job-fair',
}

function apiOrigin(): string {
  const value = import.meta.env.VITE_API_BASE_URL?.trim()
  if (value) return value.replace(/\/$/, '')
  if (import.meta.env.DEV) return 'http://127.0.0.1:8000'
  throw new Error('The registration service is not configured yet.')
}

function newKey(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(24))
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
}

async function sendRegistration(
  eventId: EventId,
  payload: unknown,
  key: string,
  resume: File | null,
): Promise<Receipt> {
  const headers = new Headers({ 'Idempotency-Key': key })
  let body: string | FormData

  if (eventId === 'job-fair') {
    // The browser supplies the multipart boundary; do not set Content-Type.
    const form = new FormData()
    form.append('payload', JSON.stringify(payload))
    if (resume) form.append('resume', resume, resume.name)
    body = form
  } else {
    headers.set('Content-Type', 'application/json')
    body = JSON.stringify(payload)
  }

  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), 45_000)

  try {
    const response = await fetch(apiOrigin() + eventPath[eventId], {
      method: 'POST',
      headers,
      body,
      credentials: 'omit',
      cache: 'no-store',
      signal: controller.signal,
    })

    const result = await response.json().catch(() => null)
    if (!response.ok) {
      const error = result?.error
      const fields = Array.isArray(error?.details)
        ? error.details.map((entry: { field?: string; message?: string }) =>
          [entry.field, entry.message].filter(Boolean).join(': ')
        ).join('; ')
        : ''
      throw new Error(fields || error?.message || `Registration failed (${response.status}).`)
    }

    const receipt = result?.data
    if (typeof receipt?.registration_id !== 'string' ||
        typeof receipt?.lookup_token !== 'string') {
      throw new Error('Could not verify the registration response. Retry without changing your details.')
    }
    return receipt as Receipt
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('The request timed out. Retry without changing your details; your registration will not be duplicated.')
    }
    if (error instanceof TypeError) {
      throw new Error('Unable to contact the registration service. Check your connection and retry.')
    }
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}

interface Attempt {
  signature: string
  resume: File | null
  key: string
}

/** Keep a stable idempotency key for an unchanged form and the same chosen file. */
export function useRegistrationRequest() {
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)
  const inFlight = useRef(false)
  const attempt = useRef<Attempt | null>(null)

  async function submit(eventId: EventId, payload: unknown, resume: File | null = null) {
    if (inFlight.current) return

    const signature = JSON.stringify({ eventId, payload })
    if (!attempt.current ||
        attempt.current.signature !== signature ||
        attempt.current.resume !== resume) {
      attempt.current = { signature, resume, key: newKey() }
    }

    inFlight.current = true
    setBusy(true)
    try {
      const receipt = await sendRegistration(eventId, payload, attempt.current.key, resume)
      if (resume && !receipt.resume_received) {
        throw new Error('The server did not confirm the resume upload. Retry without changing your details.')
      }
      attempt.current = null
      navigate('/registration-success', {
        replace: true,
        state: {
          eventId,
          registrationId: receipt.registration_id,
          lookupToken: receipt.lookup_token,
        },
      })
    } finally {
      inFlight.current = false
      setBusy(false)
    }
  }

  return { busy, submit }
}
