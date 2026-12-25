# TechVenture 2027 — Frontend

**Where Innovation Meets Opportunity | PCU**

Hey team! This is the React website for TechVenture 2027, our 36-hour Hackathon, Startup Conclave and Job Fair. Participants can explore the events, read FAQs, check out sponsors and register for free.

The registration forms on the `aryan` branch are now connected to our FastAPI backend. They're no longer just demo forms: successful submissions receive a real registration ID from the server.

## Quick start — open the frontend in your browser

If you already have the latest code on the `aryan` branch, open VS Code in the repository root and run:

```powershell
git branch --show-current
cd frontend
npm ci
npm run dev
```

Check that the first command returns `aryan`. Once Vite starts, open **[http://localhost:5173](http://localhost:5173/)** in Chrome, Edge or your preferred browser. If the terminal prints a different port, use that URL instead.

That's all you need to view the website and work on the UI. For a first-time clone, see the setup steps below. To actually submit registrations, start `backend-v2` as well (Section 3) and set `VITE_API_BASE_URL` in `frontend/.env.local`.

## 1. Tech stack

| Technology | What we're using it for |
| --- | --- |
| React 19 | Components, pages and form state |
| TypeScript 6 | Type-safe frontend code |
| Vite 8 | Local development and production builds |
| React Router 7 | Navigation and individual website pages |
| CSS | Premium theme, responsive layouts and animations |
| Lucide React | Icons |
| Orbitron and Space Grotesk | Typography |
| Fetch API | Communicating with our FastAPI backend |

The backend uses Python, FastAPI and SQLAlchemy, with SQLite for local testing and PostgreSQL planned for AWS. There is no direct database connection from React.

## 2. Get the project running

You'll need Git, Node.js LTS with npm, and an editor (we use VS Code). Install Python as well if you intend to test registrations locally. Docker and AWS access are not required for basic frontend development.

Once the integration branch is published, use the actual repository URL shared by the team:

```powershell
git clone --branch aryan "<REPOSITORY-URL>"
cd Techventure27
```

Replace `<REPOSITORY-URL>` before running this. If your cloned folder has a different name, use that folder instead.

Already have the repository? Save or commit your existing work first, then run these from its root:

```powershell
git status --short
git fetch origin
git switch aryan
git pull --ff-only origin aryan
```

If the branch has not yet been published, ask the team for the integration files. If the pull cannot fast-forward, stop and coordinate rather than forcing it.

Confirm you're on the right branch:

```powershell
git branch --show-current
```

It should return `aryan`. Leave `main` untouched until we've reviewed and approved the integration.

### Install the frontend dependencies

From the repository root:

```powershell
cd frontend
node --version
npm --version
npm ci
```

`npm ci` installs the dependencies from our committed `package-lock.json` so the team uses the same dependency versions. If Node.js or npm isn't recognized, install Node.js and reopen your terminal.

### Configure the API URL

Create a file named `.env.local` inside `frontend/`. If one already exists, keep the existing settings and add or update this line:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The value is the backend's base URL, not a registration endpoint. Do not include `/api` or `/docs` at the end. The frontend adapter adds the correct API path.

### Start the frontend

```powershell
npm run dev
```

Open the URL printed in your terminal, normally [http://localhost:5173](http://localhost:5173/). Keep the terminal running while developing. Ctrl+C stops the server.

You can browse and work on the UI without starting the backend, but registrations will not submit successfully until it is running.

## 3. Run the complete website with the backend

The repo has an existing `backend/` folder and our updated `backend-v2/` folder. **Use `backend-v2`**, which runs API version **1.1.0**.

Follow the [backend setup guide](../backend-v2/README.md) to create the virtual environment, configure `.env`, install Python dependencies and run the database migrations.

Once you've completed those steps, open a separate terminal at the repo root and start the API:

```powershell
cd backend-v2
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

If you've used another virtual environment, replace the Python path with your own. The terminal's working directory must still be `backend-v2`.

Check the API at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Swagger should show version 1.1.0 and the `/api/v2/registrations/` endpoints. Check the database readiness at [http://127.0.0.1:8000/health/ready](http://127.0.0.1:8000/health/ready).

Keep both servers running:

| Server | Local URL |
| --- | --- |
| React / Vite | `http://localhost:5173` |
| FastAPI | `http://127.0.0.1:8000` |

The backend allows both `http://localhost:5173` and `http://127.0.0.1:5173` by default. If Vite starts on another port, stop the other frontend process or add the exact new origin to `CORS_ORIGINS` in `backend-v2/.env`. Restart the backend after changing its config. Restart Vite after editing `.env.local`.

## 4. Where to find things in the code

```text
frontend/
├── public/                 Static files and assets
├── src/
│   ├── components/         Navbar, footer, hero, intro, reusable form fields
│   ├── data/               Event information, FAQs and registration rules
│   ├── layouts/            Shared website layout
│   ├── lib/                API connection and registration request logic
│   ├── pages/              Individual website pages and registration forms
│   ├── styles/             Theme, registration styles and responsive CSS
│   ├── App.tsx             Route definitions and intro transition
│   └── main.tsx            React entry point
├── package.json            Dependencies and scripts
├── package-lock.json       Locked dependency versions
├── vite.config.ts          Vite configuration
└── .env.local              Your local API address (create this yourself)
```

A few files you'll use often:

| File | What to change there |
| --- | --- |
| `src/data/events.ts` | Event content, event paths and registration links |
| `src/data/faqs.ts` | Frequently asked questions |
| `src/components/ParticipantFields.tsx` | Reusable participant form fields |
| `src/data/registration.ts` | Shared participant structure, team sizes and validation |
| `src/lib/registrationApi.ts` | API URL, payload conversion, submission, retry and error handling |
| `src/pages/*RegistrationPage.tsx` | Event-specific registration forms |
| `src/pages/RegistrationSuccessPage.tsx` | Registration receipt and confirmation |
| `src/styles/PremiumTheme.css` | Shared visual theme |
| `src/styles/FinalResponsive.css` | Responsive layout adjustments |

If you are editing registration fields, remember to check the backend contract too. Changing a label or visual style is fine, but changing the submitted field names or registration rules may require a coordinated backend change.

## 5. Website pages

| Route | Page |
| --- | --- |
| `/` | Homepage |
| `/about` | About TechVenture |
| Event-specific routes | Hackathon, Startup Conclave and Job Fair details (defined in `src/data/events.ts`) |
| `/sponsors` | Sponsors |
| `/faqs` | FAQs |
| `/register` | Choose an event to register for |
| `/register/hackathon` | Hackathon registration |
| `/register/startup-conclave` | Startup Conclave registration |
| `/register/job-fair` | Job Fair registration |
| `/registration-success` | Confirmation after successful submission |

The cinematic intro is handled by `App.tsx` and `IntroScreen.tsx`. It plays once per browser session when storage is available and respects the reduced-motion preference. Keep accessibility and mobile responsiveness in mind when working on animations.

## 6. How registration works

The three events have different forms:

- **Hackathon:** teams of 2–4 participants, including the team leader.
- **Startup Conclave:** individual or team of 2–4. Idea name and description are optional.
- **Job Fair:** individual. Organization information and a PDF resume are optional; the maximum resume size is 5 MiB.

Hackathon and Startup participants must provide organization type and name. For Job Fair, both can be omitted, but we don't accept only half of the organization information. All three forms require consent.

The flow is simple:

```text
Participant fills in the form
        ↓
Frontend checks input and consent
        ↓
API request with an Idempotency-Key
        ↓
FastAPI validates, checks duplicates and saves data
        ↓
HTTP 201 + real registration ID and private status token
        ↓
Registration Successful page
```

The API response is what confirms a successful registration. Don't create fake client-generated registration IDs or redirect to success if the backend returns an error.

An idempotency key helps avoid duplicate submissions when the same request is retried. The frontend retains the key while the form and selected file stay unchanged during that submission attempt. If a request times out, retry without editing the form or refreshing the page. The database also blocks active duplicates by email or phone for the same event.

The confirmation page comes from the navigation state returned after registration. Opening it directly without receipt state shows a "No Confirmed Registration" message. Participants should keep their registration ID and private token. Receipt is not the same as organizer approval.

### Registration API endpoints

| Frontend form | Backend endpoint | Format |
| --- | --- | --- |
| Hackathon | `POST /api/v2/registrations/hackathon` | JSON |
| Startup Conclave | `POST /api/v2/registrations/startup` | JSON |
| Job Fair | `POST /api/v2/registrations/job-fair` | Multipart FormData |

Job Fair sends JSON in the `payload` field and an optional file in `resume`. Let the browser set the multipart content type and boundary.

For exact request fields and response formats, read the [website API contract](../backend-v2/docs/WEBSITE_API.md). Older `/api/registrations` demo routes are not the contract for these forms.

The backend also provides receipt lookup, admin login, registration management and exports. These are API features; a separate admin frontend and public status lookup page are not part of this integration yet.

## 7. Test the frontend before pushing

We're testing a real website, so make sure the UI looks good **and** submits correct data.

### Build and lint

Run in `frontend/`:

```powershell
npm run build
npm run lint
```

The build checks TypeScript and bundles the production frontend into `dist/`. Linting checks code quality separately. A successful build does not mean the browser registration flows have all been tested.

You can preview a built version using:

```powershell
npm run preview
```

Use the URL printed in the terminal. If the preview uses a different origin from the dev server, allow that exact origin in the local backend CORS settings before testing registrations.

### Browser test checklist

Use fictional names and contact details, and a harmless test PDF. Never upload someone's real resume to the development environment.

- [ ] Check the homepage, event pages, links, navigation and mobile layouts.
- [ ] Register a Hackathon team of 2, then a team of 4. A team of 1 or 5 should not be accepted.
- [ ] Register for Startup Conclave as an individual and with a team. Test optional idea fields.
- [ ] Register for Job Fair without a resume, then with a small PDF using a new fictional contact.
- [ ] Try incomplete forms, invalid contact information, missing consent and an oversized or non-PDF file.
- [ ] Submit the same contact again for the same event. The backend should reject the duplicate.
- [ ] Check loading states and visible API error messages. With the backend stopped, submission should fail rather than show a success receipt.
- [ ] Confirm that a successful submission shows a real ID and that the admin API can find the matching record.
- [ ] Check keyboard navigation, focus, labels and reduced-motion behavior.

If a form fails, open browser DevTools (F12), choose Network, and inspect its registration request. Check the endpoint, HTTP status and error message. Avoid sharing private tokens, participant data or PDF contents in screenshots.

Common responses: `201` (registered), `409` (duplicate), `422` (validation), `413` (too large), `403` (registration closed), `429` (too many requests), `503` (service unavailable).

## 8. Production deployment

The frontend is a Vite single-page application. We can build it for Vercel or another approved hosting platform (including university hosting). The build command is `npm run build` and the output directory is `dist` inside `frontend/`. Hosting should be configured to serve `index.html` for React Router page routes, so refreshing a page like `/register/hackathon` doesn't return a 404. Check the actual hosting configuration before deploying.

For a deployed frontend, set `VITE_API_BASE_URL` in the build environment to the final **HTTPS API origin** supplied by the college AWS team. Vite embeds this value at build time; rebuild/redeploy when it changes. Our backend must allow the deployed frontend's exact HTTPS origin in `CORS_ORIGINS`.

Never put backend passwords, receipt secrets, AWS access keys or admin tokens into a `VITE_` variable. These variables are visible in the browser. The website should call FastAPI; it should never access RDS or private S3 objects directly.

AWS deployment is still pending. The local frontend build is not a production deployment. See the [AWS handoff](../backend-v2/docs/AWS_DEPLOYMENT.md) for the backend side of deployment.

## 9. Current status

- Actual React frontend build passed on Aryan's laptop.
- Hackathon registration succeeded through the real website.
- All three registration endpoints were tested on a separate local backend (45 automated tests and 41 live HTTP checks across the backend).
- Full browser testing of the Startup Conclave and Job Fair forms, linting, and production hosting verification are still pending.
- Real AWS RDS, S3 and SES verification and load testing are pending.
- Resume files are quarantined. Malware scanning and authorized retrieval must be completed before accepting real resumes.
- The backend analytics issue has been fixed and verified through regression testing.

## 10. Troubleshooting

| Issue | Try this |
| --- | --- |
| `npm` is not recognized | Check your Node.js installation and reopen the terminal. |
| Dependency errors | Run `npm ci` in `frontend/`; check your Node version. Don't change the lockfile just to silence an error. |
| Registration service unavailable | Check the backend is running on port 8000, the API URL and Swagger version. |
| CORS error | Check the frontend's actual origin against `backend-v2/.env`; restart the API after updating it. |
| API returns 404 on a form | Check that you're running `backend-v2`, version 1.1.0, not the original backend. |
| Build succeeds but registration fails | Build success doesn't check the API. Inspect the Network request and backend response. |
| Refresh gives a page-not-found on a deployed site | Check the host's SPA fallback/rewrite settings. |

## Working together

Use `aryan` for this integration and review changes before merging into `main`. Keep components readable, avoid unrelated UI changes inside backend-integration commits, and test on both desktop and mobile before sharing your work.

Do not commit `node_modules/`, generated `dist/`, `.env.local`, API tokens, PDF uploads or real participant data. Check `git status --short` before staging; only include the files you're actually responsible for. Don't use `git add .` blindly when the repo contains unrelated changes.

If anything breaks, send the team the page URL, reproduction steps and the relevant error, keeping sensitive data out of your message. We'll fix it together.

Happy building!
