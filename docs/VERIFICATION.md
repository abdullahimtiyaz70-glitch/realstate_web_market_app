# Verification record

Verified locally on 18 November 2026 with Node.js 22.23.0. The project is a local educational application; no production deployment or real property verification is claimed.

## Automated checks

- ESLint checks the client, server and tests.
- Vitest: **15 tests across two files**. Tests use isolated SQLite databases; the persistence test closes and reopens a disposable file-backed database.
- TypeScript checks the client, server and tests; Vite generates the compiled frontend.
- Prettier checks source and documentation formatting, preserving the pre-existing `AGENTS.md`.

Tests cover catalogue size/diversity; combined search/filter/sort; malformed inputs and literal search wildcards; registration and password hashing; hashed cookie sessions, expiry, tampering and logout; admin self-registration rejection; cross-origin and content-type rejection; account-specific favourites; inquiry visibility/replies; unavailable properties; provider CRUD, ownership, and input validation; admin visibility/assignment; deletion confirmation and cascades; non-destructive seeding and disk persistence.

## Browser and data flow

Chromium checks exercised the real interface and API, backed by the local SQLite file:

- Seeker demo sign-in, saved property, comparison selection, and inquiry submission.
- Inquiry remained visible after full navigation/reload; provider could read and reply.
- Provider created a listing with the form; the listing remained present after reload.
- Administrator searched the temporary listing, deactivated it, restored it, and deleted it after typing its exact title. Public detail access returned 404 while hidden. The temporary listing was removed afterward.
- Two-property comparison rendered both listings and their attribute rows.
- Desktop and mobile screenshots captured under `output/playwright/` (local verification output, excluded from version control).
- Mobile discovery at 390px: document width 390px and no broken property images. Hero typography adjusted after visual inspection.
- The compiled application is served by `npm start`, including direct React Router URL navigation.

## Dependency audit

`npm audit --omit=dev --audit-level=high` reports **zero vulnerabilities**. Directly affected runtime dependencies were updated and the checks rerun.

The complete audit still reports **11 high findings in the development dependency tree**, all associated with the `picomatch` advisory `GHSA-fc5q-39xc-vjpf` and dependent tools. The audit currently marks all picomatch versions as affected. Updating Vite/Vitest/tsx removed the other reported findings; forcing the remaining suggested downgrades would replace working toolchains and is not applied. These findings are not included in the runtime-only audit result. Recheck the full audit when patched development dependencies become available.

The build prints React Router’s module-level `use client` bundling warnings. This is a browser-rendered application and does not use React Server Components; its compiled routes are checked in Chromium.
