// Runs on the Next.js server, not in the browser. It forwards the question to
// the Python API, so the API address and key are never sent to the browser.

import { cookies } from "next/headers";
import { COOKIE, readSession } from "../../../lib/session";

export const maxDuration = 60; // Gemini can need several SQL rounds

export async function POST(request) {
  // the page is guarded by proxy.js, the API needs its own check
  if (!readSession((await cookies()).get(COOKIE)?.value)) {
    return Response.json({ detail: "please log in" }, { status: 401 });
  }

  const backend = process.env.BACKEND_URL || "http://127.0.0.1:8000";

  try {
    const response = await fetch(`${backend}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": process.env.DEMO_API_KEY || "",
      },
      body: await request.text(),
    });
    return Response.json(await response.json(), { status: response.status });
  } catch {
    return Response.json({ detail: "backend is offline" }, { status: 502 });
  }
}
