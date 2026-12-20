import { cookies } from "next/headers";
import { COOKIE, MAX_AGE_SECONDS, checkPassword, createSession } from "../../../lib/session";

export async function POST(request) {
  if (!process.env.AUTH_SECRET) {
    return Response.json({ detail: "Login is not set up: see web/.env.example" }, { status: 500 });
  }

  const { username = "", password = "" } = await request.json();
  const user = String(username).trim().toLowerCase();

  if (!checkPassword(user, password)) {
    await new Promise((resolve) => setTimeout(resolve, 800)); // slows down guessing
    return Response.json({ detail: "Wrong username or password." }, { status: 401 });
  }

  (await cookies()).set(COOKIE, createSession(user), {
    httpOnly: true, // JavaScript in the browser cannot read it
    sameSite: "lax",
    secure: request.headers.get("x-forwarded-proto") === "https",
    maxAge: MAX_AGE_SECONDS,
    path: "/",
  });
  return Response.json({ user });
}
