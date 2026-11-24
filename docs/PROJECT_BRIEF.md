# EstateHub implementation brief

Reference: the user-supplied `EstateHub_Case_Study_DSU.pdf` (29 pages). This project implements its role-based real estate marketplace as a local educational application. Requirements are taken from the case study; the visual design and source code are newly authored.

## Requirement mapping

| Requirement                  | Implementation                                                                                                                       |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| FR-01: discovery and details | `/`, `/properties/:id`; search, location, transaction, category, budget, bedroom filters; sorting, pagination, details and galleries |
| FR-02: accounts              | Sign-in/register dialog, seeker/provider self-registration, scrypt hashing, hashed cookie sessions, logout revocation                |
| FR-03: favourites            | `/saved`; seeker-owned SQLite relations, idempotent save and removal                                                                 |
| FR-04: inquiries             | Property contact form, `/inquiries`, provider/admin inbox, replies and closed status                                                 |
| FR-05: provider management   | `/dashboard`; create/read/update/delete owned properties and set availability                                                        |
| FR-06: administration        | Search all listings; assign providers, deactivate, restore, and title-confirmed permanent deletion                                   |
| Comparison                   | `/compare`; up to three listings, browser-persisted shortlist, aligned attributes                                                    |
| Demonstration data           | 30 fictional properties, 29 Bengaluru neighbourhoods, three roles, repeatable non-destructive seed                                   |
| Responsive/accessibility     | Mobile navigation, adaptable layouts, semantic controls, labels, native dialog focus management, reduced-motion support              |
| Reliability                  | Relational constraints, indexed search fields, isolated automated tests, CI checks                                                   |

## Architecture and data

React Router manages public, account and dashboard pages. A shared context stores account state, favourites, comparison IDs and notifications. The browser consumes same-origin JSON endpoints from Express. SQLite stores users, hashed sessions, properties, favourites, inquiries and the seed version.

Properties reference an owner. Favourites belong to a seeker. Inquiries reference both a seeker and a property; the current owner receives them. Ownership reassignment transfers access to existing property inquiries. Property deletion cascades to its favourites and inquiries; deactivation hides the listing without deleting it. Availability (`available`, `sold`, `rented`) is independent of administrative visibility.

Categories are **Apartment**, **Villa**, **Plot**, and **Commercial**, chosen to make the brief’s four-category requirement concrete. Photo uploads are intentionally outside scope; provider forms select bundled illustrative images. Comparing uses local storage; account-based saved homes use SQLite.

## Acceptance walkthrough

1. Search for Whitefield, filter apartments, select a budget, change sort and inspect a listing.
2. Sign in as seeker, save the listing and add it to comparison. Add a second listing and compare attributes.
3. Send an inquiry from the property page; reload the inquiry history.
4. Sign in as provider. Create a listing, edit it, reload, and update availability. Reply to the seeker’s inquiry.
5. Sign in as admin. Search a listing, assign its provider, deactivate it, verify it is absent from public discovery, and restore it.
6. Delete a temporary listing by typing its full title. Verify it stays deleted after restart.
7. Run the automated checks. API tests independently exercise unauthorized and wrong-owner requests.

## Explicit boundaries

No maps, verified ownership, AI valuation, live market feeds, payment processing, external chat, legal contracts, actual visit scheduling, or real notifications are implemented. Fictional seed data and illustrative photography must not be presented as verified inventory. This project does not inherit the case study’s historical test or CI claims; verification results belong to this implementation.
