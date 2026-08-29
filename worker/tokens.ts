/**
 * Opaque single-use tokens for the confirmation and unsubscribe links.
 *
 * The raw token is handed to the subscriber and never stored; the database
 * keeps only its SHA-256. Lookups hash the incoming token and match on that,
 * so the stored value is not itself a usable credential.
 */

const TOKEN_BYTES = 32;

/** 256 bits of CSPRNG output, base64url so it survives a URL untouched. */
export function generateToken(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(TOKEN_BYTES));
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export async function hashToken(token: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(token));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/**
 * Addresses are the primary key, so they have to be normalised before they get
 * anywhere near the table or the same person signs up twice. Case is folded on
 * the whole address: the local part is technically case-sensitive per RFC 5321,
 * but no mail provider in practice treats it that way, and honouring it here
 * would let `Rob@` and `rob@` become two rows and two emails.
 */
export function normaliseEmail(raw: string): string {
  return raw.trim().toLowerCase();
}

/**
 * Deliberately not a full RFC 5322 parser — that accepts things no mail
 * provider will, and the confirmation step is what actually proves the address
 * exists. This rejects the shapes that are certainly wrong.
 */
export function isPlausibleEmail(email: string): boolean {
  if (email.length < 3 || email.length > 254) return false;
  if (/\s/.test(email)) return false;
  return /^[^@,;:<>"\\]+@[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/.test(
    email,
  );
}

/**
 * What a log line may say about a subscriber. Logs ship to Grafana Cloud and an
 * email address is personal data, so only the domain and a short hash go out —
 * enough to spot one address being hammered, not enough to rebuild the list.
 */
export async function emailLogRef(email: string): Promise<string> {
  const at = email.lastIndexOf("@");
  const domain = at === -1 ? "invalid" : email.slice(at + 1);
  return `${(await hashToken(email)).slice(0, 12)}@${domain}`;
}
