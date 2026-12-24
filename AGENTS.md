
# AGENTS.md — Project Development Rules

## 1. Development Approach

This project follows Spec-Driven Development (SDD).

- Understand the problem before writing code.
- Read all relevant project documentation before starting work.
- Never invent business requirements.
- Ask for clarification when requirements are unclear.
- Build the MVP first. Avoid unnecessary features and overengineering.
- Prefer simple, maintainable and reliable solutions.

## 2. Source of Truth

Read the following files before implementing any feature:

- `AGENTS.md` — Development rules
- `CLIENT-BRIEF.md` — Original problem and business requirements
- `TECH-REQUIREMENTS.md` — Technical decisions and constraints
- `specs/<feature>/spec.md` — Feature requirements
- `specs/<feature>/plan.md` — Implementation approach
- `specs/<feature>/tasks.md` — Implementation tasks

If requirements conflict or are missing, stop and ask.

Do not write feature code until the specification, plan and tasks have been approved.

## 3. Feature Development Workflow

Follow this sequence for every feature:

1. Create a feature branch.
2. Write the feature specification.
3. Get specification approval.
4. Create the implementation plan.
5. Break the plan into small tasks.
6. Write acceptance tests.
7. Implement one task at a time.
8. Run tests and verify the implementation.
9. Review changes.
10. Create a pull request and merge after approval.

Do not skip steps without explicit permission.

## 4. Specification Rules

Every feature specification must include:

- Feature objective
- User stories
- Functional requirements with unique IDs
- Business rules
- Acceptance criteria using Given / When / Then
- Edge cases
- Error handling requirements
- In-scope and out-of-scope functionality

Acceptance criteria must be measurable and testable.

## 5. Planning and Task Rules

Every implementation plan must define:

- Architecture and technical approach
- Files and components to create or modify
- Data models and API contracts, when required
- Dependencies
- Validation and error handling
- Testing strategy

Every task must have:

- Unique task ID
- Related requirement IDs
- Clear implementation instructions
- Dependencies
- "Done when" acceptance checks

Keep tasks small enough to complete and verify independently.

## 6. Implementation Rules

- Work on only one approved task at a time.
- Read existing code before modifying it.
- Reuse existing components and utilities.
- Do not modify unrelated files.
- Do not introduce new dependencies without approval.
- Do not change approved architecture without discussion.
- Keep business logic separate from UI components.
- When a requirement changes, update the specification, plan and tasks before changing the implementation.
- Stop after completing the assigned task.

## 7. Git and Branching Rules

- Keep `main` stable and deployable.
- Never implement features directly on `main`.
- Create feature branches from the latest `main`.

Branch naming:

- `setup/project`
- `feature/01-feature-name`
- `fix/issue-name`
- `release/demo`

Use descriptive commit messages:

- `docs: define feature specification`
- `test: add feature acceptance tests`
- `feat: implement approved feature`
- `fix: resolve validation issue`

Do not commit, push, merge or perform destructive Git operations without approval.

## 8. Code Quality

- Use consistent naming conventions.
- Prefer TypeScript with strict typing.
- Avoid unnecessary `any` types.
- Keep functions focused and readable.
- Avoid duplicated logic.
- Remove unused imports and code.
- Handle loading, empty, success and error states.
- Follow the project's existing folder structure and conventions.

## 9. UI/UX Rules

- Follow a mobile-first, responsive design approach.
- Maintain consistent typography, colors and spacing.
- Use reusable UI components.
- Provide accessible labels and keyboard navigation.
- Display meaningful validation and error messages.
- Avoid unnecessary animations and visual clutter.
- Prioritize usability over decoration.

## 10. Security and Privacy

- Never hardcode API keys, tokens or passwords.
- Store secrets in environment variables.
- Never expose server-side secrets to the browser.
- Maintain `.env.example` with placeholder values.
- Validate all untrusted inputs on the server.
- Enforce authorization where required.
- Never expose sensitive user information in logs.
- Use clearly labeled sample data for demonstrations.

## 11. Testing Rules

- Write tests before implementing testable business logic.
- Map tests to acceptance criteria.
- Test valid inputs, invalid inputs and edge cases.
- Mock external services where appropriate.
- Never remove or weaken tests just to make them pass.
- Run the relevant tests, lint, type checks and build commands.
- Do not claim a test passed unless it was actually executed.

## 12. AI Integration Rules

When AI functionality is required:

- Use only approved models and providers.
- Keep API calls and secret keys on the server.
- Validate AI-generated structured outputs.
- Treat model outputs as untrusted data.
- Handle errors, timeouts and rate limits.
- Provide deterministic fallbacks where possible.
- Never present fabricated information as verified facts.

## 13. Task Completion Report

After completing every task, report:

- Task ID and status
- Files created or modified
- Implementation summary
- Tests executed and actual results
- Manual verification steps
- Known limitations or blockers

Then stop and wait for approval before starting the next task.

## 14. Hackathon Constraints

- Prioritize working features over feature quantity.
- Focus on solving the actual problem.
- Avoid premature optimization.
- Avoid unnecessary external integrations.
- Keep the application deployable throughout development.
- Clearly distinguish real functionality from simulated demo data.
- Reserve sufficient time for testing, deployment and presentation.

## 15. Definition of Done

A feature is complete only when:

- Approved requirements are implemented.
- Acceptance criteria are satisfied.
- Relevant tests pass.
- No known critical errors remain.
- Documentation is updated.
- The developer has reviewed and approved the changes.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
