// Shared participant structure

export interface Participant {
  fullName: string
  email: string
  phone: string
  organizationType: string
  organizationName: string
}

export const organizationTypes = [
  'University',
  'College',
  'Company',
  'Other',
]

export const MAX_HACKATHON_TEAM_SIZE = 4

export const MAX_RESUME_SIZE = 5 * 1024 * 1024


// Create an empty participant

export function createEmptyParticipant(): Participant {
  return {
    fullName: '',
    email: '',
    phone: '',
    organizationType: '',
    organizationName: '',
  }
}


// Validate participant information

export function validateParticipant(
  participant: Participant,
  requireOrganization = true
): string | null {

  const requiredFields = [
    participant.fullName,
    participant.email,
    participant.phone,
  ]

  if (requiredFields.some((value) => value.trim() === '')) {
    return 'Please complete all required participant details.'
  }

  // Organization information can be optional for individual applicants

  const hasOrganization =
    participant.organizationType.trim() !== '' ||
    participant.organizationName.trim() !== ''

  if (requireOrganization || hasOrganization) {

    if (
      !participant.organizationType.trim() ||
      !participant.organizationName.trim()
    ) {
      return 'Please complete the organization information.'
    }
  }

  // Validate the contact number

  const phoneDigits = participant.phone.replace(/\D/g, '')

  const validPhoneCharacters = /^[+\d\s()-]+$/.test(
    participant.phone
  )

  if (
    !validPhoneCharacters ||
    phoneDigits.length < 7 ||
    phoneDigits.length > 15
  ) {
    return 'Please enter a valid contact number.'
  }

  return null
}


// Preliminary resume file validation

export function validateResume(file: File): string | null {

  const isPdf =
    file.name.toLowerCase().endsWith('.pdf') &&
    (file.type === 'application/pdf' || file.type === '')

  if (!isPdf) {
    return 'Only PDF resume files are accepted.'
  }

  if (file.size === 0) {
    return 'The selected file is empty.'
  }

  if (file.size > MAX_RESUME_SIZE) {
    return 'Resume file size must not exceed 5 MB.'
  }

  return null
}