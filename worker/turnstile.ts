/**
 * Server-side Turnstile verification.
 *
 * The widget's client-side token proves nothing on its own — it has to be
 * redeemed against siteverify, which is also what makes it single-use. Skipping
 * this step leaves the endpoint open to anyone who reads the page source.
 */

const SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify";

export interface TurnstileResult {
  ok: boolean;
  /** Turnstile's own error codes, for logs. Never shown to the caller. */
  errorCodes: string[];
}

export async function verifyTurnstile(
  token: string,
  secretKey: string,
  remoteIp: string | null,
  fetcher: typeof fetch = fetch,
): Promise<TurnstileResult> {
  if (!token) return { ok: false, errorCodes: ["missing-input-response"] };

  const body = new FormData();
  body.append("secret", secretKey);
  body.append("response", token);
  if (remoteIp) body.append("remoteip", remoteIp);

  let response: Response;
  try {
    response = await fetcher(SITEVERIFY_URL, { method: "POST", body });
  } catch {
    // Fail closed. An unreachable siteverify is rare; treating it as a pass
    // would turn every Cloudflare blip into an open relay for the send path.
    return { ok: false, errorCodes: ["siteverify-unreachable"] };
  }

  if (!response.ok) return { ok: false, errorCodes: [`siteverify-http-${response.status}`] };

  const outcome = (await response.json()) as {
    success?: boolean;
    "error-codes"?: string[];
  };

  return { ok: outcome.success === true, errorCodes: outcome["error-codes"] ?? [] };
}
