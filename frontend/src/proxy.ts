import { clerkMiddleware } from "@clerk/nextjs/server";

// Enables Clerk auth context for auth.protect() in server components
// (see src/app/(app)/layout.tsx). Route protection lives in the layout,
// not here, so new (app) routes are covered automatically.
export default clerkMiddleware();

export const config = {
  matcher: [
    // Skip Next.js internals and static files.
    "/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|ico|css|js|map|txt|xml|json|webmanifest)$).*)",
    // Always run for API routes.
    "/(api|trpc)(.*)",
  ],
};
