import { Link } from 'react-router-dom'
import { ChevronDown, ArrowUpRight } from 'lucide-react'

import { faqs } from '../data/faqs'

import '../styles/InfoPages.css'
import '../styles/Announcements.css'

function FAQPage() {
  return (
    <div className="page-container info-page">

      {/* FAQ page introduction */}
      <section className="info-hero">

        <p className="info-eyebrow">
          TECHVENTURE 2027
        </p>

        <h1 className="info-title">
          Frequently Asked <span>Questions.</span>
        </h1>

        <p className="info-description">
          Official answers will be added as event details
          are finalized.
        </p>

      </section>

      {/* Questions are generated from centralized FAQ data */}
      <ul className="faq-list">

        {faqs.map((faq) => (
          <li key={faq.id} className="faq-item">

            {faq.answer ? (

              /* Expandable accordion when an answer is available */
              <details className="faq-details">

                <summary className="faq-question">

                  <span>{faq.question}</span>

                  <ChevronDown
                    size={20}
                    aria-hidden="true"
                  />

                </summary>

                <p className="faq-answer">
                  {faq.answer}
                </p>

              </details>

            ) : (

              /* Display questions without inventing answers */
              <div className="faq-question">
                <span>{faq.question}</span>
              </div>

            )}

          </li>
        ))}

      </ul>

      {/* Additional participant information */}
      <section className="faq-support">

        <h2>Need more information?</h2>

        <Link to="/about" className="glass-button">
          About TechVenture
          <ArrowUpRight size={18} aria-hidden="true" />
        </Link>

      </section>

    </div>
  )
}

export default FAQPage