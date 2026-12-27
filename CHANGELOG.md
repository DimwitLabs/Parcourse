# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.10.3] - 2026-12-27

### Fixed

- A short toast no longer stretches to the width of a longer one shown with it.

### Changed

- Dependencies updated: yt-dlp, which keeps YouTube transcripts working, plus FastAPI, Uvicorn, SQLModel, Authlib, psycopg and LiteLLM.

## [1.10.2] - 2026-12-09

### Changed

- Dependencies updated: yt-dlp, which keeps YouTube transcripts working, plus Vite and snapDOM.

## [1.10.1] - 2026-12-09

### Security

- **AI Errors:** When an AI request fails, you see a plain message. The provider's own error, which could show part of the instance's key to any member, now stays in the server log.

### Fixed

- **Rejected AI Keys:** If your key is rejected, the message says so and links to **Settings**. On a shared key, members are told to ask their admin or add their own.

## [1.10.0] - 2026-12-09

### Added

- **AI From the Environment:** Set `AI_PROVIDER`, `AI_MODEL`, `AI_API_KEY` and `AI_API_BASE` and everyone on the instance has AI without touching **Settings** ([docs](https://docs.parcourse.study/self-hosting/providers#setting-the-provider-from-the-environment)).

### Changed

- **Safer Restores:** `restore.sh` loads the dump next to your live database and swaps it in at the end. A bad dump leaves your data alone ([docs](https://docs.parcourse.study/self-hosting/backups#restoring)).
- Only an admin can connect Ollama or any other provider that takes a server URL ([docs](https://docs.parcourse.study/self-hosting/providers#running-a-local-model)).
- The backend tells you at startup if `DATABASE_URL` isn't PostgreSQL.
- Dependencies updated across the backend and the frontend.

### Security

- **Single Sign-On:** Accounts are matched by email only if your provider verified the address. If yours never says, as with Entra ID, set `OIDC_TRUST_EMAIL=true` ([docs](https://docs.parcourse.study/self-hosting/single-sign-on#who-can-sign-in)).
- **Passwords:** Ten wrong passwords in a row pause sign-in for that address for fifteen minutes ([docs](https://docs.parcourse.study/self-hosting/troubleshooting#too-many-wrong-passwords)). A new password signs you out everywhere else, and a temporary one only lets you set your own.
- Other small security fixes.

### Fixed

- **A Whole Class at Once:** Thirty people can make courses and submit quizzes together. If the instance is full, you're asked to try again in a minute.
- **Better Quizzes:** Written answers are graded together, so long quizzes finish. Your answers save as you type, a blank answer isn't counted as answered, and your score is kept even if the knowledge graph update fails.
- **Courses Survive a Bad Question:** A broken question from the AI is dropped, where it used to fail the whole course. Asking for the same video in two tabs makes one course.
- **Cheatsheets Try Again:** A failed sheet gets two more tries, then another when you open it. An empty sheet isn't shown as ready.
- **Tidy Leaves a Good Graph Alone:** Concepts get short names, and Tidy only suggests a change when something is actually wrong.
- **Phones:** The field you're typing in stays above the keyboard, and tapping one doesn't zoom the page on iPhone. Messages show at the top where the keyboard can't cover them. The menu and your notes fill the screen, and the video's fullscreen button shows on Android. iPhone uses YouTube's own. Choosing Light or Dark also colours the browser's own bars, and the notes editor keeps the line you're typing above the iPhone keyboard. The dimming behind a pop-up now reaches the top and bottom of the screen on iPhone.
- A server restart doesn't sign you out.
- Single sign-on keeps the video the extension handed over.
- A failed request shows an error where quiz history and the notebook used to go blank.
- The quiz button at the end of a section leaves fullscreen first.
- People blocked by YouTube at the same moment share one VPN reconnect.

## [1.9.2] - 2026-11-25

### Fixed

- **Every CORS Origin Counts:** An entry in `CORS_ORIGINS` with a trailing slash, a stray space or a capital letter no longer gets refused, and the backend logs the addresses it allows when it starts ([#80](https://github.com/DimwitLabs/Parcourse/issues/80)).

### Changed

- Backend dependencies updated.

## [1.9.1] - 2026-11-18

### Added

- **OpenAI-compatible Provider:** Connect any server that speaks OpenAI's API, like OpenWebUI, with its URL and a model, plus a key unless your server doesn't need one ([#79](https://github.com/DimwitLabs/Parcourse/issues/79)).

### Changed

- **Python 3.15:** The backend image runs on Python 3.15, and dependencies are updated across the backend and the frontend.
- **Saved Settings Show:** A saved server address, and any other setting that isn't a key, shows in its box instead of looking empty.

### Fixed

- **Testing a Saved Connection:** Changing one field and pressing **Test** uses your saved values for the rest instead of leaving them blank.

### Removed

- **OpenAI-like Provider:** It was in the provider list but could never answer a chat.

## [1.9.0] - 2026-10-13

### Added

- **Design System:** `frontend/design-system.html` shows every shared component in every state, in both themes. Run it with `npm run design-system` in `frontend/`, or open `/design-system.html` while the stack runs. Click a colour to copy its hex.

### Changed

- **Dialogs:** Escape or a click outside closes a dialog, focus goes back to the button that opened it, and a dialog that's busy saving stays open.
- **Dropdowns and Menus:** They open above everything, so a dialog's or card's edge no longer cuts them off, and they work from the keyboard.
- **Toasts:** Errors stay until you dismiss them, toasts show over an open dialog, and screen readers announce them.
- **Focus Rings:** Every text field shows a ring when you tab into it.
- **Phone Layout:** Settings tabs stay on one line and scroll instead of squeezing into vertical letters, and stat cards sit two across.
- **Extension:** The popup's style picker uses real radio buttons, and a failed hand-over now says so in the popup and with a red `!` on the icon.
- **One Version:** The brand package and the extension now carry Parcourse's version, and CI fails a push where any of them disagree.

## [1.8.2] - 2026-10-06

### Changed

- Dependencies updated across the backend and the frontend.

## [1.8.1] - 2026-09-19

### Removed

- The landing page and its deploy job from the base repo to reduce bloat for self-hosters.

### Changed

- Brand images ship in `@dimwitlabs/parcourse-brand`.

## [1.8.0] - 2026-09-17

### Added

- **Learning Styles:** Pick how you like to be asked in **Settings**: `Explorer`, `Quick Study`, `Deep Diver`, `Storyteller`, `Practitioner` or `Exam Ready`. Each sets the mix of choice-based and written questions and how hard they push.
- **Restyle One Course:** **Regenerate course** can switch a single course's style without changing your default.
- **Style Pills:** A course shows its style on the course page, the home screen and the notebook.
- **Extension Style Switcher:** The [Parcourse Extension](https://chromewebstore.google.com/detail/parcourse/mfbdlecghmjmdafjfhnckjjhpjdonolg) popup can pick a style for the course it starts. The extension moves to `1.8.0`.
- **Tidy Your Graph:** Tidy suggests renames, merges and moves for your knowledge graph. Untick what you disagree with, or reply for a new suggestion, before saving.
- **Brand Package:** `@dimwitlabs/parcourse-brand` includes the new styles, and its dropdown can show icons.

### Changed

- **Your Knowledge Graph Is _Truly_ Yours:** Each person now has their own graph instead of sharing concepts across the instance. Upgrading copies each person's concepts, mastery and courses.
- **Fields Stay Broad:** Fields are named in a word or two, like `Finance`, and a narrower field becomes a topic once a broader one turns up.
- **Tidier Graph Toolbar:** Zoom is now one slider with its reset built in, and the graph controls share the height and colour of the view switcher beside them.
- **Exact Question Counts:** Courses ask for an exact number of questions per section instead of a range models kept rounding down.

### Fixed

- No more reloading to see a regenerated course.
- Rolling the database all the way back and upgrading again no longer fails on leftover types.

## [1.7.1] - 2026-09-15

### Fixed

- **Components Keep Their Own Look:** Menus, dialogs, tooltips, toasts, dropdowns, cards and buttons in `@dimwitlabs/parcourse-brand` now set their own alignment and type instead of borrowing them from the page around them. Placed inside a centred page, the account menu used to centre its name and email, and the theme switch inside it bunched to one side. Nothing changes in how Parcourse itself looks.

## [1.7.0] - 2026-09-14

### Added

- **Single Sign-On:** Sign in with an account you already use. Parcourse supports OIDC directly, so the same four settings work with `Zitadel`, `Keycloak`, `Auth0`, `Entra`, `Okta`, and `Google`. Layer `docker-compose.oidc.yml` over whichever compose file you already run. The button only appears when it has been set up, and the password sign-in form stays exactly where it was. It reads **Continue with SSO** unless you say otherwise: `OIDC_NAME` fills in the blank, and `OIDC_LABEL` sets the whole sentence when that shape does not suit you.
- **Adding People Follows Suit:** On an instance with a provider, **Add user** asks for an address and nothing else. On an instance without a provider (simple auth), the password is generated by an admin and reset by the user on first login.
- **Provisioning On Your Terms:** An email address no one uses is rejected by default, so a provider serving an entire company does not silently turn into a long list of accounts on your instance. If you want people to be able to sign themselves in, turn it on with `OIDC_AUTO_PROVISION`.
- **One Way In:** Set `OIDC_ONLY=true` and your provider becomes the only way to sign in. Off by default, and Parcourse refuses to start if you turn it on without a provider configured.
  - The password form goes from the login screen, **Settings** stops offering to change a password, and an admin cannot set one, because a password on such an instance could never be used.
  - Suspending somebody at your provider stops them signing in to Parcourse as well, though a session they already hold lasts until it expires (24 hours by default).
  - The login screen hands you straight to the provider, and signing out keeps you signed out until you choose to sign in again.
  - An existing account is matched by email even when the provider does not mark the address as verified, since the provider is the only one vouching for anyone.
- **Set Your Own Password:** Account Settings now has a card for changing your password without waiting to be forced into it. If you signed in through a provider and have no password, the same card offers to set one, so you still have a way in on a day the provider is unavailable.
- **Session Length:** `JWT_EXPIRY_HOURS` sets how long a sign-in lasts, and now reaches the container from `.env` like everything else. It was read by the backend but passed by none of the compose files, so the default of 24 hours was the only value you could have. On an instance where the provider is the only way in, this is what decides how soon a suspension there stops somebody here.
- **Backup Recipes:** `scripts/backup.sh` and `scripts/restore.sh` for the bundled database, and a page in the docs covering both.
- **Admin Escape Hatch:** `docker compose exec backend python -m manage reset-password you@example.com` can help set an admin's password from the host in case the admin forgets their password.
- **Brand Package:** The stylesheet, colours and logos now live in `@dimwitlabs/parcourse-brand`, published to GitHub Packages with every release, so anything built alongside Parcourse can look exactly like it.

### Changed

- **Postgres 18:** The bundled database moves from Postgres 16 to 18, and the volume now mounts at `/var/lib/postgresql` instead of `/var/lib/postgresql/data`, which is where the 18 images keep it. If you are using the bundled database, consider reading [Upgrading](https://docs.parcourse.study/self-hosting/upgrading) before you upgrade.
- **Pre-built Frontend Image:** It used to compile itself on every start, which made each restart slow and kept a full toolchain in the runtime image; the image is `64 MB`, dropping from a whopping `469 MB`. `VITE_API_BASE_URL` is read when the container starts, so changing it needs a restart rather than a rebuild.
- Containers now run as an unprivileged user instead of privileged.
- **Signing Moved Off An Abandoned Library:** `python-jose` has not been maintained for some time, and everything that reads a token now goes through `joserfc` and `authlib` instead. Sessions issued before the upgrade keep working, so nobody is signed out by it.

### Fixed

- **Upgrades Show Up Straight Away:** The frontend now tells browsers to check for a new page on every visit, so an upgrade is no longer hidden behind a cached copy of the old one.

### Security

- Changing a password now asks for the current one. An account that signs in through a provider and has no password is the exception, because the provider has already settled who it is.

## [1.6.1] - 2026-09-05

### Added

- **Chrome Extension:** You can now add the official [Parcourse Extension](https://chromewebstore.google.com/detail/parcourse/mfbdlecghmjmdafjfhnckjjhpjdonolg) to Chrome or Chromium-based browsers instead of loading the folder yourself.

### Security

- **Set Your Own Secrets:** The compose files no longer carry a working `ENCRYPTION_KEY`. Every instance that never set one was encrypting its stored provider keys with a value published in this repository, and any instance that kept `JWT_SECRET=change-this-in-production` could have its sign-in tokens forged. Both are now required, and the app refuses to start with either the old published value.
- Your instance will not start after this upgrade until you have set both. `.env.example` has the command to generate each one sitting above it. A fresh `ENCRYPTION_KEY` leaves the provider API keys already stored unreadable, so enter those again afterwards; a fresh `JWT_SECRET` signs everyone out, and nothing worse.

## [1.6.0] - 2026-09-02

### Added

- **Clearer Attribution:** Showcase the creator and have a link to their channel in every place. It's always important to keep the creator front and center for us.
- **Cleaner Regeneration:** A course is rebuilt where it stands rather than deleted and made again. It keeps its id, so your notes and its place in the knowledge graph can be kept, each behind its own toggle.

### Changed

- Regenerating a course clears its quiz answers, drafts, scores and section progress.

### Fixed

- A course listed against a concept in the knowledge graph is named by its video rather than by its opening section.

### Removed

- A transcript is fetched once, used for the course and its cheatsheet, and then discarded from memory, never to be stored.

## [1.5.3] - 2026-08-30

### Added

- **Browser Extension:** A Chrome extension that notices when you are watching a YouTube video and turns it into a course in one click, without copying the link across. Nothing is added to YouTube and nothing on the page is read.
- The home screen accepts a video handed over in the address, as `/?v=<id>`. Arriving signed out, the sign-in screen keeps hold of the video and the course starts once you are through.

### Fixed

- Creating a course from a video you already have opens the course you made rather than running the whole generation again to arrive back at it. Then, it shows a relevant toast. The mechanism for this existed but this short-circuiting saves time.

## [1.5.2] - 2026-08-29

### Added

- **Full Screen Knowledge Graph:** The knowledge graph fills the window from a button in the corner of the canvas to view it properly as your nodes increase.
- Better iconography, hierarchy and component for Fields, Topics and Skills selector.
- The landing page deploys itself on every push to `main` rather than waiting for someone to go and pull it.
- **Theme on the Landing Page:** A system, light and dark picker in the page's nav, remembered between visits, where the page used to follow the system only.

### Changed

- **License and Attribution:** Parcourse is now licensed under AGPL-3.0 rather than Apache 2.0. Running it unmodified changes nothing for self-hosters, but a modified copy offered to others over a network must publish its source. Also added a clear mention of who owns the video and that Parcourse does not store any content and simply stores markers to the content that is and continues to be hosted on YouTube.
- Notes and Cheatsheet use the toast system now instead of written messages.
- Add formatters for `K`, `M` etc. as Skills cascade into big numbers quite quickly.
- To save space and for better UX, the mastery legend is now a pill in the corner of the canvas that opens to say what each colour means.
- The course page drops its Notes link now that the tab beside it opens the same page.
- **Landing Page:** Newly designed landing page which brings the whole app's tutorial and flow into an introduction for the platform all at once.
- **Shared Palette:** The app, the docs and the landing page read their colours from a single `shared/tokens.css` to avoid design drift.

### Fixed

- Line up cheatsheet bullets and section numbers on mobile displays, with the number sitting above the bullets and the section head centred on the title's first line.
- Drag and pan the knowledge graph with a finger. Only pinch-to-zoom worked on touch before.
- The end of section card sits below the video with a gap rather than merging into it, and its buttons take clicks again. The scrim it dims the video with used to paint over the card, which is what made them dead.
- **Not now** hands the video back and plays it, in fullscreen as well as on the page, rather than dismissing the card and leaving it paused.
- The self-hosting terminal fits on a phone. It ran wider than the screen and was cut off, with no way to scroll to the rest of the command.
- Screen readers and read-aloud get the landing page's explanations instead of the simulated app screens behind them. On a phone those explanations were hidden outright, so almost nothing was read at all.

## [1.5.1] - 2026-08-28

### Fixed

- A concept shared with another account names only your own courses in its tooltip.
- An admin opening someone else's knowledge graph sees the concepts they hold, not the courses behind them.
- Mastery rolls up on every view, so a field or a topic reads as the weakest thing beneath it.
- Pages keep to the width of the screen on a phone.
- The background canvas is drawn once on the login and setup screens.

### Changed

- The connection test names the JSON mode in words and explains it on hover.

### Removed

- The domain tier, which nothing ever created.

## [1.5.0] - 2026-08-27

### Added

- **Notes:** Every course has a sheet of its own, on a tab at the right edge of the course screen. It saves itself as typing stops, understands light markdown and styles it as you write, and prints as an image or a PDF. It also has a page of its own, reached from the course, the notebook or a quiz result.
- **Section Stops:** The video pauses at the end of each section rather than crossing into the next one unannounced, and offers that section's quiz. Dragging the scrubber past a boundary skips the stop.
- **The Creator's Chapters:** A video that already has chapters asks whose to use before the course is written. Chapters that sell rather than teach are dropped either way.

### Changed

- The database is versioned with Alembic and migrates itself on start. Adding a column no longer passes silently.
- Section cards carry the timestamp they begin at.

### Fixed

- Deleting a course now takes its notes and its cheatsheet with it.

## [1.4.0] - 2026-08-24

### Added

- **Documentation:** A documentation site at [docs.parcourse.study](https://docs.parcourse.study) is finally live!
- **Finding a Course:** The notebook sorts, filters and searches. Sort by when a course was made, by title, or by how far through it you are. Filter to what has not been started, what is underway, or what is finished. And search everything a course holds, its heading, its section titles and summaries, the takeaways and the quiz questions, rather than the title alone, so a course can be found by something said inside it.

### Changed

- Loading states show as a toast at the foot of the window, with a spinner, rather than a line of plain text.

### Fixed

- The cheatsheet reads on the page the way it reads in the saved image. The points were set a weight heavier and a line tighter than the sheet they export to.

## [1.3.0] - 2026-08-24

### Added

- **Cheatsheets:** Every course has a one-page recap, written back over the transcript as the points worth remembering rather than a summary of what each section covered. Definitions, figures and the mistakes the speaker warns about, one line each, with a timestamp that opens the video at that moment. It is written in the background while the course is generated, so it is waiting by the time it is wanted, and it saves as an image or a PDF on Parcourse paper.
- **Forgetting a Concept:** A concept can be dropped from your knowledge graph without touching anyone else's. Forgetting one asks first, and names everything that goes with it, since a topic without its field has nothing left to hang from.
- **Only YouTube Links:** The bar on the home screen takes a YouTube link and nothing else. Anything else is refused as it is pasted, and every shape YouTube uses is accepted: watch, youtu.be, shorts, embed, live, and the mobile and music subdomains.
- **Changing Servers:** A deployment behind the VPN no longer gives up the first time YouTube turns it away. It asks for a different server and tries again, waiting less on each attempt, and only says so once the reconnects run out. `VPN_ROTATIONS` sets how many, and zero keeps the old behaviour.

### Changed

- The `development` branch and image is now the more cutting-edge set of features while `main` and `latest` are more about stability.

### Fixed

- Deleting a course no longer strands the concepts around it. Anything a surviving concept still belongs to is kept as well.
- A concept on the knowledge graph can be clicked without being dragged out of place, and carries a ring under the pointer so it reads as something to click.
- The generation pills are back to the look the dark theme accidentally changed.

## [1.2.0] - 2026-08-20

### Added

- **Dark Theme:** Every screen has a dark counterpart, warm charcoal rather than black, with the sage green carried through and a wordmark drawn for it. Auto, Light and Dark sit in the profile menu, and on the sign-in, setup and password screens.
- The choice is remembered and applied before the page paints, so a dark session never flashes white, and it reaches any other tab already open. The landing page follows the system the same way.

### Changed

- The knowledge graph exports with a transparent background, as an SVG or a PNG, so it sits on whatever it is dropped into, and is drawn light whichever theme it was exported from.
- A shared result card stays on light paper, since it is read wherever it is sent rather than here.

### Fixed

- Every colour and corner the stylesheet asks for now has a name that exists. Five were referenced and never defined: the generation pills lost their background and their pending dot, an empty-state line its softer grey, and a dropdown row its rounded corners.
- The zoom controls on the knowledge graph carry icons rather than characters, so they sit level with Reset beside them.
- The theme control is a radio group, so the arrow keys move through it and it reads as one choice of three rather than three switches.
- A browser that refuses local storage no longer takes the app down on load.

## [1.1.1] - 2026-08-19

### Changed

- **Submitting Again:** A graded quiz no longer offers to "Submit Quiz" as though nothing had happened. The button reads Submit again, and the last score sits above it, linking to that result.
- The small icon buttons carry the app's own hint instead of the browser's tooltip. A locked one now explains itself: a course finished by passing its quiz reads Mastered.

### Fixed

- Opening a page starts at its top. Going back still returns to where you were.
- The done tick on a notebook card is drawn at the size of the icons beside it.

## [1.1.0] - 2026-08-19

### Added

- **Shareable Result Cards:** A quiz result can be sent out as a picture. The card is drawn as the results page reads: the score in its ring inside the dashed frame, the performance summary beside it, and the tutor's analysis under both. A phone hands it to whatever it shares with; a desktop puts it on the clipboard, or saves it where the clipboard is refused.

### Changed

- **Score Ring:** The ring behind the score is held back from the arc at both ends, with rounded caps on each, in the manner Material draws a circular indicator. It closes into a full ring at a perfect score. The same treatment carries onto the shared card.
- **Configuring AI:** On a phone, where nothing can be hovered, the create bar fills itself on arrival and settles as a Configure AI button, so what it does when tapped is what it looks like.

### Fixed

- **Create Bar:** A long button label no longer pushes itself out of the bar on a narrow screen, which was also what let the whole page be dragged sideways.
- **Long Titles:** A page heading wraps on a phone rather than running off the edge, and an unbroken string anywhere breaks instead of widening the page.
- **Generation Pills:** The spinner sits against the middle of its label rather than the top of its first line.
- **Knowledge Graph:** The granularity pills, the zoom and export controls, and the legend are centred on a phone instead of hugging the left edge. The empty-state line wraps instead of being cut off, and has dropped an icon that read as a share button.

## [1.0.2] - 2026-08-19

### Added

- **Quiz History Improvements:** Every attempt at a quiz is kept and can be opened again. A course that has been attempted carries a history icon beside regenerate and delete, on the course page and on its notebook card, leading to a list of attempts newest first: each with its score, its number, and the attempt that first earned mastery flagged.
- **Prettier Quiz Results:** Animations! The score ring fills, a tick lands, and the course is done: no separate button to remember if you achieve the criteria.
- **Added Version Pill:** The profile menu carries the version the instance is running and links to that release on GitHub, so a deployment can be placed against this changelog without opening a shell.

### Fixed

- **Knowledge Graph:** Making a course no longer paints its concepts as studied. A node stays new until something has actually been scored against it.
- **Scores:** A half mark now reads as the rounded score it is graded against, marked with an asterisk, so the ring and the number in it agree.
- **Admin Area:** The admin is listed apart from the people using the instance, and the Admins count, which could only ever be one, is gone.  
- **Mobile Fixes:** The description under a heading sits below it rather than beside it, admin rows keep their controls inside the card, and the course actions stay reachable on a screen too narrow for the sidebar.
- **Landing Page:** The email field carries its own frame once the form stacks, the copy is centred rather than justified, and type comes down a step to match the heading.

## [1.0.1] - 2026-08-18

### Changed

- **Transcription:** Transcripts are fetched with `yt-dlp`, which is a more robust library and works significantly better across different hosts. A transcript is stored against its video, so we only fetch a video once in the entire lifetime of a deployment.
- **Proxy Support:** YouTube refuses transcript requests from the addresses rented servers have, so a deployment on one fetches through a proxy named by `YTDLP_PROXY`, or through the VPN that `docker-compose.ghcr-vpn.yml` runs beside it. A home machine needs none of it so can use the standard `docker-compose.yml`.
- Passwords are hashed with `bcrypt` directly, dropping the unmaintained `passlib` wrapper. Existing passwords keep working, and a password longer than bcrypt can read is now refused when it is set rather than silently truncated.

### Fixed

- **Logging:** `LOG_LEVEL` sets how much the backend says for itself, from `debug` to `critical`, defaulting to `info`.
- A password can be revealed while signing in, setting the instance up, or changing it, instead of being typed blind.
- Video titles keep the capitalisation YouTube gave them, instead of being title-cased into `Dna Explained`.

## [1.0.0] - 2026-08-17

### Added

- **Course Generation:** Transcript extraction, a guardrail check that the video is actually educational, then AI-generated sections, summaries, multiple-choice and theory questions.
- **Quiz Scoring:** Multiple choice is scored by match; theory answers are graded by the AI against a reference answer across accuracy, completeness and relevance, with written feedback.
- **Knowledge Graph:** Concepts are extracted per course into fields, topics and skills, deduplicated by label across the instance, with mastery tracked per user.
- **Quality-of-Life:** Course regeneration is supported with feedback from the user for videos. The platform also detects if something is not a course and flags it during generation itself.
- **Provider-agnostic:** Pick one from a dropdown and the form adapts to the fields it needs, from a single API key to a local Ollama URL or three AWS fields. Model suggestions are offered per provider, and any model ID is accepted. Note that not all models are tested and if you face any problems, please raise an [issue](https://github.com/DimwitLabs/Parcourse/issues).
- **Multi-user System:** The admin can set a system-level AI configuration and invite more users. The admin gets a generated password that they can edit and share with the users if they want. The user can then set their own password. If the user chooses, they can override the admin's AI model too.
- **Bring-Your-Own-DB:** The app ships with Postgres, but points at any you already have, Supabase and Neon included. Paste the connection string your provider gives you, pick the schema with `DB_SCHEMA` and it is created for you, and run `docker-compose.external-db.yml` to leave the bundled database out.
