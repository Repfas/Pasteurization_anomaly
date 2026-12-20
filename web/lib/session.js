// A login session is a cookie "user.expiry.signature". Only the server knows
// AUTH_SECRET, so nobody can write a valid cookie by hand.
import { createHash, createHmac, timingSafeEqual } from "node:crypto";

export const COOKIE = "moo_session";
export const MAX_AGE_SECONDS = 8 * 60 * 60; // one work shift

// demo accounts; the passwords come from web/.env.local
const passwords = () => ({
  qa: process.env.QA_PASSWORD,
  production: process.env.PRODUCTION_PASSWORD,
  engineer: process.env.ENGINEER_PASSWORD,
  ppic: process.env.PPIC_PASSWORD,
  admin: process.env.ADMIN_PASSWORD,
});

const sign = (text) =>
  createHmac("sha256", process.env.AUTH_SECRET).update(text).digest("hex");

const same = (a, b) =>
  timingSafeEqual(createHash("sha256").update(a).digest(), createHash("sha256").update(b).digest());

export function checkPassword(user, password) {
  const accounts = passwords();
  if (!Object.hasOwn(accounts, user) || !accounts[user]) return false;
  return same(String(password), accounts[user]);
}

export function createSession(user) {
  const payload = `${user}.${Date.now() + MAX_AGE_SECONDS * 1000}`;
  return `${payload}.${sign(payload)}`;
}

// returns the username, or null if the cookie is missing, forged or expired
export function readSession(token) {
  if (!token || !process.env.AUTH_SECRET) return null;
  const [user, expires, signature] = token.split(".");
  if (!signature || !same(signature, sign(`${user}.${expires}`))) return null;
  return Number(expires) > Date.now() ? user : null;
}
