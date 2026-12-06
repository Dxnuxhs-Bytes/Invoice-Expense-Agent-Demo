# Invoice Expense Agent — Frontend

The React and TypeScript frontend for the Invoice and Expense Processing Agent.

## Technology
- React and TypeScript
- Vite
- Tailwind CSS
- Axios for API communication

## Development
Install dependencies:

    npm install

Start the development server:

    npm run dev

## Validation

    npx tsc --noEmit
    npm run build

## Docker
The production frontend is served by Nginx. The Nginx configuration proxies `/api/` requests to the backend service.

For full application setup, prerequisites, and deployment instructions, see the [project README](../README.md) and [deployment guide](../docs/DEPLOYMENT.md).
