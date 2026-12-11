"use client";

import { useEffect, useState } from "react";
import { mintDemoToken } from "@/lib/demo";
import { DEMO_MODE_ENABLED } from "@/lib/api";

export default function DemoGate({
  children,
}: {
  children: React.ReactNode;
}) {
  const [ready, setReady] = useState(!DEMO_MODE_ENABLED);
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    // Demo minting is explicit opt-in (NEXT_PUBLIC_DEMO_MODE=true, aligned
    // with backend DEMO_MODE). Otherwise render immediately as Clerk auth.
    if (!DEMO_MODE_ENABLED) {
      return;
    }
    let active = true;
    void mintDemoToken().then((demo) => {
      if (!active) return;
      setDemoMode(Boolean(demo));
      setReady(true);
    });
    return () => {
      active = false;
    };
  }, []);

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-sm text-muted">
        Preparing demo data…
      </div>
    );
  }

  return (
    <>
      {demoMode && (
        <div
          role="status"
          className="bg-primary px-4 py-1.5 text-center text-xs font-medium text-white"
        >
          Demo mode — sample data
        </div>
      )}
      {children}
    </>
  );
}
