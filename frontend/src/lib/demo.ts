import { API_BASE, setDemoToken } from "@/lib/api";

export type DemoTokenResponse = {
  token: string;
  user_id: string;
  topics: unknown[];
};

/**
 * Mint a short-lived demo token when demo mode is enabled.
 * Returns null when the endpoint is unavailable so the Clerk path stays intact.
 */
export async function mintDemoToken(): Promise<DemoTokenResponse | null> {
  try {
    const res = await fetch(`${API_BASE}/demo/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
    if (!res.ok) return null;

    const data = (await res.json()) as Partial<DemoTokenResponse>;
    if (typeof data.token !== "string" || !data.token) return null;

    setDemoToken(data.token);
    return {
      token: data.token,
      user_id: typeof data.user_id === "string" ? data.user_id : "",
      topics: Array.isArray(data.topics) ? data.topics : [],
    };
  } catch {
    return null;
  }
}
