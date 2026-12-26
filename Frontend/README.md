# StudentPlace frontend

React, TypeScript and Vite. See the [main README](../README.md) for setup.

```bash
npm run dev      # http://localhost:5173
npm run lint
npm run build
```

Set `VITE_API_URL` if the API is not at `http://localhost:8000`.

## Browser tests

These click through the real app, so they need the API and the frontend running
(see the main README) and a database holding only fresh demo data. They add and
change data: use a throwaway database and reset it before every run.

```bash
npx playwright install chromium   # once
npm run test:e2e
```

Console lines about status 401 or 422 are expected; the tests try invalid input on
purpose. Screenshots are saved to `e2e/screenshots`.
