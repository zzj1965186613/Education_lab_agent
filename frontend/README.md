# Frontend Workspace Shell

TASK-109 establishes a no-install Next.js App Router scaffold for the Educational Lab Agent workspace.
TASK-207 adds the local experiment design UI flow for project creation, design requests, and structured design inspection.

Current scope:

- Static workspace navigation.
- Project creation and design request UI backed by contract-shaped local data.
- Structured TASK-206 design JSON display, including review-required design content and `knowledge_refs`.
- Package scripts for future local development.
- `npm run test` uses Node's built-in test runner and does not require installing new frontend dependencies.

Out of scope:

- Authentication.
- Real API integration or backend persistence.
- Dataset upload, analysis, report generation, PPT generation, RAG, or artifact downloads.
- `node_modules`, lock files, build output, or a running dev server.

Run `npm install` only in a later approved dependency setup task.
