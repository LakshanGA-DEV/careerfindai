# Security and privacy

## Accounts

- Passwords are hashed with Argon2id and need at least 10 characters.
- The session cookie is HttpOnly and SameSite=Lax, and in production it is sent over HTTPS only. The database keeps a hash of the token.
- Signing out, changing the password and deleting the account end sessions on the server.
- Sign-in takes the same time whether or not an account exists, and attempts are limited per address and per account.

## Access

- Every personal query is filtered by the signed-in user. A test signs in as a second person and tries to read and change every kind of record of the first. The answer is always 404.
- The administration area answers 404 to everyone else. The first administrator is made on the command line.

## Input

- Requests are validated with Pydantic, and database access goes through SQLAlchemy with bound parameters.
- Changes from another site are refused by checking `Origin`.
- Job descriptions are reduced to plain text when they are read and shown as text, never as HTML.
- Links must use `http` or `https`. The page after signing in can only be on this site.
- The content security policy allows scripts, styles and connections from this site only.

## Resumes

- Reading starts only after consent.
- The type is decided from the content. PDF and DOCX up to 5 MB are accepted. Macros and files that unpack to more than 40 MB are refused.
- Files are stored under random names outside the web root and are served only to their owner.
- Found skills are suggestions. Nothing is added until you confirm it.
- Deleting a document removes the file and its text.

## Your data

- *Settings* has a download of everything stored about you, and account deletion, which removes rows and files.
- GitHub import reads public repository names, descriptions, topics and languages after consent. It does not read code.
- Logs contain ids, paths and counts. They do not contain passwords, resumes or interview answers. Error records keep the kind and place of an error, not its message.
- Dictated answers reach the server as text only. The browser may use its maker's service to recognise the sound, and the page says so before the microphone is used.
- There are no trackers or outside scripts. Fonts and the Python runtime come from the same site.

## Known limits

- **Rate limits are kept in memory.** With several API processes, each one counts separately. Use a shared limiter in front then.
- **No email.** Addresses are not verified and a forgotten password can only be reset by whoever runs the server. Do not open this to the public before adding both.
- **Inline scripts** are allowed by the content policy, because Next.js needs them for static pages.
- Files are not scanned for viruses. They are only opened by their owner.
- The project has had tests and a review by its author, but no outside security audit.

If you find a vulnerability, please open an issue that asks for a private contact, without the details.
