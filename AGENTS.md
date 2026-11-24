# Repository Guidelines

## Project Structure & Module Organization

This directory is currently empty: no application code, tests, assets, dependency manifests, or Git metadata exist. Establish the layout when adding the first implementation. Suggested directories are `src/` for application modules, `tests/` for automated tests, `public/` for static assets, and `docs/` for architecture and setup notes. Keep related functionality together and update this guide when the actual structure is established.

## Build, Test, and Development Commands

No build system, package manager, or runnable commands are configured yet. When introducing tooling, document dependency installation, local development, production builds, linting, and testing in `README.md`. Provide reproducible commands through the chosen manifest or task runner. Do not assume commands such as `npm test` work until their scripts exist.

## Coding Style & Naming Conventions

Follow the conventions of the selected language and framework. Configure a formatter and linter with the first code contribution, and use consistent indentation throughout each file. Prefer descriptive names, small modules, and clear boundaries between presentation, business logic, and data access. Record concrete naming rules once the technology stack is selected.

## Testing Guidelines

No test framework or coverage threshold is configured. Introduce an appropriate framework alongside functional code, document test discovery and execution, and cover meaningful behavior and regressions. Use descriptive test names that identify the behavior and expected outcome. Keep tests independent of production credentials and live services.

## Commit & Pull Request Guidelines

No Git history exists to establish a commit convention. Use short, imperative commit subjects, such as `Add property search form`, and keep changes focused. Pull requests should describe the change, link relevant issues, report validation performed, and include screenshots for visible interface changes.

## Security & Agent Instructions

Keep secrets out of version control; provide placeholder configuration examples when needed. Agents must read `/Users/shinobi/.codex/RTK.md` and prefix shell commands with `rtk`; use `rtk proxy <command>` when direct support is unavailable.
