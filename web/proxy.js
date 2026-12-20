// Runs before a page is served: visitors without a session go to /login.
import { NextResponse } from "next/server";
import { COOKIE, readSession } from "./lib/session";

export function proxy(request) {
  if (readSession(request.cookies.get(COOKIE)?.value)) return NextResponse.next();
  return NextResponse.redirect(new URL("/login", request.url));
}

export const config = { matcher: ["/"] };
