import { cookies } from "next/headers";
import { COOKIE, readSession } from "../../../lib/session";

export async function GET() {
  const user = readSession((await cookies()).get(COOKIE)?.value);
  return Response.json({ user }, { status: user ? 200 : 401 });
}
