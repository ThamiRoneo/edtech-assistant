"use client";

import { useEffect, useState } from "react";
import { mintDemoToken } from "@/lib/demo";

export default function DemoGate({
  children,
}: {
  children: React.ReactNode;
}) {
  const [ready, setReady] = useState(false);
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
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
