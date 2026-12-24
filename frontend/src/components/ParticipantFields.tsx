import { organizationTypes } from '../data/registration'

import type { Participant } from '../data/registration'

interface ParticipantFieldsProps {
  idPrefix: string
  participant: Participant
  onChange: (participant: Participant) => void
  requireOrganization?: boolean
}

function ParticipantFields({
  idPrefix,
  participant,
  onChange,
  requireOrganization = true,
}: ParticipantFieldsProps) {

  // Update a single participant field

  function updateField(
    field: keyof Participant,
    value: string
  ) {
    onChange({
      ...participant,
      [field]: value,
    })
  }

  return (
    <div className="form-grid">

      {/* Full name */}
      <div className="form-field">

        <label htmlFor={`${idPrefix}-name`}>
          Full Name *
        </label>

        <input
          id={`${idPrefix}-name`}
          name={`${idPrefix}-name`}
          type="text"
          placeholder="Enter full name"
          value={participant.fullName}
          maxLength={100}
          required
          onChange={(event) =>
            updateField('fullName', event.target.value)
          }
        />

      </div>

      {/* Email address */}
      <div className="form-field">

        <label htmlFor={`${idPrefix}-email`}>
          Email Address *
        </label>

        <input
          id={`${idPrefix}-email`}
          name={`${idPrefix}-email`}
          type="email"
          placeholder="example@email.com"
          value={participant.email}
          maxLength={254}
          required
          onChange={(event) =>
            updateField('email', event.target.value)
          }
        />

      </div>

      {/* Contact number */}
      <div className="form-field">

        <label htmlFor={`${idPrefix}-phone`}>
          Contact Number *
        </label>

        <input
          id={`${idPrefix}-phone`}
          name={`${idPrefix}-phone`}
          type="tel"
          placeholder="Enter contact number"
          value={participant.phone}
          maxLength={25}
          required
          onChange={(event) =>
            updateField('phone', event.target.value)
          }
        />

      </div>

      {/* Organization type */}
      <div className="form-field">

        <label htmlFor={`${idPrefix}-organization-type`}>
          Organization Type
          {requireOrganization ? ' *' : ' (Optional)'}
        </label>

        <select
          id={`${idPrefix}-organization-type`}
          name={`${idPrefix}-organization-type`}
          value={participant.organizationType}
          required={requireOrganization}
          onChange={(event) =>
            updateField('organizationType', event.target.value)
          }
        >

          <option value="">Select organization type</option>

          {organizationTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}

        </select>

      </div>

      {/* Organization name */}
      <div className="form-field form-field-full">

        <label htmlFor={`${idPrefix}-organization-name`}>
          Organization Name
          {requireOrganization ? ' *' : ' (Optional)'}
        </label>

        <input
          id={`${idPrefix}-organization-name`}
          name={`${idPrefix}-organization-name`}
          type="text"
          placeholder="University, college, company or organization name"
          value={participant.organizationName}
          maxLength={150}
          required={requireOrganization}
          onChange={(event) =>
            updateField('organizationName', event.target.value)
          }
        />

      </div>

    </div>
  )
}

export default ParticipantFields