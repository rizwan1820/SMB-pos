This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

Run commands from `frontend/`. Use npm with the existing `package-lock.json` (lockfile v3). Follow [root engineering rules](../AGENTS.md) and obtain approval before installing or changing dependencies. After install approval, restore locked dependencies:

```powershell
npm ci
```

Then run the development server:

```powershell
npm run dev
```

Other declared scripts are `npm run build`, `npm run start` (after a successful build), and `npm run lint`. For a type check without emitted cache, use `node node_modules/typescript/bin/tsc --noEmit --incremental false`. These are available commands, not claims of successful execution; see the root command table for dated evidence. Frontend/browser test tooling is NOT ESTABLISHED and is a milestone 0 prerequisite. Do not introduce alternative package-manager lockfiles.

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
