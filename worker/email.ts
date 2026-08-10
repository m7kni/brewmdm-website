/**
 * The one email this site sends: confirm your address.
 *
 * Built on the BrewMDM transactional email system (Claude Design project
 * `81cc5060-9b88-4e63-9962-28fea12a348f`, `email/layout.gohtml`). That system is
 * Go templates for the control plane; this is a port of the same shell to the
 * Worker, so the two stay visually identical without sharing a renderer.
 *
 * Its rules, kept: one 600px table-based shell, inline styles with class hooks
 * for a `prefers-color-scheme` override, no images, no web fonts, no
 * JavaScript, one action per email, and a safety note above the hairline rule
 * saying what has *not* happened.
 *
 * Its one rule deliberately broken: "no unsubscribe link -- all six are
 * transactional". This one is consent mail for a launch list, so it carries an
 * unsubscribe link and the RFC 8058 headers, and the footer says the opposite
 * of the control plane's. Sending list mail without them is a deliverability
 * penalty and defeats the point of storing an unsubscribe token at all.
 *
 * Sent through the Cloudflare Email Service binding, so there is no API key to
 * hold. `EMAIL_FROM` must sit on a domain onboarded with
 * `wrangler email sending enable`, or every send fails E_SENDER_NOT_VERIFIED.
 */

export interface ConfirmationEmail {
  to: string;
  confirmUrl: string;
  unsubscribeUrl: string;
  expiresAt: Date;
  now: Date;
}

/* Subject: Confirm your BrewMDM launch email */
const SUBJECT = "Confirm your BrewMDM launch email";

export async function sendConfirmationEmail(env: Env, message: ConfirmationEmail): Promise<void> {
  await env.EMAIL.send({
    to: message.to,
    from: { email: env.EMAIL_FROM, name: env.EMAIL_FROM_NAME },
    subject: SUBJECT,
    text: text(env, message),
    html: html(env, message),
    headers: {
      // One-click unsubscribe. Gmail and Outlook surface this as a native
      // control, and its absence on a bulk-ish sender is a deliverability
      // penalty in its own right.
      "List-Unsubscribe": `<${message.unsubscribeUrl}>`,
      "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    },
  });
}

/* ── expiry ─────────────────────────────────────────────────────────────── */

/**
 * The shell shows both an absolute and a relative expiry, from one instant.
 * Absolute is the design system's detail format ("8 Aug 2026, 09:41"), with the
 * zone named -- the control plane renders for a known operator, this goes to
 * anyone, and a bare wall-clock time is ambiguous to most of them.
 */
function formatExpiry(expiresAt: Date, now: Date): { absolute: string; relative: string } {
  const absolute = new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  }).format(expiresAt);

  const days = Math.round((expiresAt.getTime() - now.getTime()) / 86_400_000);
  const relative = days === 1 ? "in 1 day" : `in ${days} days`;

  return { absolute: `${absolute} UTC`, relative };
}

/* ── plain text ─────────────────────────────────────────────────────────── */

function text(env: Env, message: ConfirmationEmail): string {
  const expiry = formatExpiry(message.expiresAt, message.now);

  return [
    "Someone asked to be told when BrewMDM launches, using this address.",
    "Open this link and we will email you once, on launch day:",
    "",
    message.confirmUrl,
    "",
    `It works once and expires ${expiry.absolute} (${expiry.relative}).`,
    "",
    "If that was not you, ignore this message. This address is not on the",
    "list until the link is opened, and nothing else is sent to it.",
    "",
    `Sent by BrewMDM at ${env.SITE_ORIGIN}.`,
    `Unsubscribe: ${message.unsubscribeUrl}`,
    "",
  ].join("\n");
}

/* ── HTML ───────────────────────────────────────────────────────────────── */

const SANS =
  "Geist, -apple-system, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif";
const MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Courier New', monospace";

/**
 * Go's html/template escapes every field in its own context. Nothing here is
 * attacker-controlled -- the URLs are built from an allow-listed origin and a
 * base64url token -- but the port should not quietly drop that property.
 */
function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function html(env: Env, message: ConfirmationEmail): string {
  const confirmUrl = escapeHtml(message.confirmUrl);
  const unsubscribeUrl = escapeHtml(message.unsubscribeUrl);
  const origin = escapeHtml(env.SITE_ORIGIN);
  const expiry = formatExpiry(message.expiresAt, message.now);

  const preheader =
    "Confirm this address and we will email you once, on the day BrewMDM launches.";

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<title>${escapeHtml(SUBJECT)}</title>
<!--[if mso]><style>body,table,td,a{font-family:Arial,Helvetica,sans-serif !important;}</style><![endif]-->
<style>
@media (max-width:620px){
  .sheet{width:100% !important;}
  .card-pad{padding:24px 20px !important;}
  .gutter{padding-left:16px !important;padding-right:16px !important;}
}
@media (prefers-color-scheme:dark){
  .bg{background-color:#100e0a !important;}
  .card{background-color:#191713 !important;border-color:#312f2a !important;}
  .inset{background-color:#0a0805 !important;border-color:#312f2a !important;}
  .t-ink,.t-ink a{color:#e7e4dd !important;}
  .t-body{color:#bab7b0 !important;}
  .t-faint,.t-muted{color:#7c7a74 !important;}
  .rule{border-top-color:#312f2a !important;}
  .dot{color:#3eaf86 !important;}
  .link{color:#3eaf86 !important;}
}
</style>
</head>
<body class="bg" style="margin:0;padding:0;width:100%;background-color:#f9f6f2;">
<span style="display:none !important;visibility:hidden;opacity:0;color:transparent;height:0;width:0;max-height:0;max-width:0;overflow:hidden;mso-hide:all;font-size:1px;line-height:1px;">${preheader}</span>
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" class="bg" style="width:100%;background-color:#f9f6f2;">
<tr><td align="center" class="gutter" style="padding:32px 24px 48px;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="600" class="sheet" style="width:600px;max-width:600px;">

<tr><td style="padding:0 4px 20px;font-family:${SANS};font-size:18px;font-weight:700;line-height:24px;mso-line-height-rule:exactly;letter-spacing:-0.02em;color:#11161f;" class="t-ink">BrewMDM<span class="dot" style="color:#00764d;">.</span></td></tr>

<tr><td class="card" bgcolor="#ffffff" style="background-color:#ffffff;border:1px solid #e0ded9;border-radius:12px;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="width:100%;"><tr><td class="card-pad" style="padding:32px;">
<p style="margin:0 0 12px;font-family:${SANS};font-size:10px;font-weight:600;line-height:14px;mso-line-height-rule:exactly;letter-spacing:0.1em;text-transform:uppercase;color:#00764d;" class="dot">Launch list</p>
<h1 class="t-ink" style="margin:0 0 14px;font-family:${SANS};font-size:22px;font-weight:600;line-height:30px;mso-line-height-rule:exactly;letter-spacing:-0.01em;color:#11161f;">Confirm your email address</h1>
<p class="t-body" style="margin:0 0 20px;font-family:${SANS};font-size:16px;line-height:26px;mso-line-height-rule:exactly;color:#343b45;">Someone asked to be told when BrewMDM launches, using this address. Confirm below and we will email you once, on launch day, and not for anything else.</p><table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 20px;"><tr>
<td class="btn" bgcolor="#00764d" style="background-color:#00764d;border-radius:8px;">
<a href="${confirmUrl}" style="display:block;padding:13px 26px;font-family:${SANS};font-size:15px;font-weight:600;line-height:20px;mso-line-height-rule:exactly;color:#ffffff;text-decoration:none;border-radius:8px;">Confirm my email</a>
</td></tr></table><table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="width:100%;margin:0 0 20px;"><tr>
<td class="inset t-faint" bgcolor="#f9f6f2" style="background-color:#f9f6f2;border:1px solid #e0ded9;border-radius:8px;padding:12px 16px;font-family:${SANS};font-size:13px;line-height:20px;mso-line-height-rule:exactly;color:#595e66;">Expires <span class="t-ink" style="font-family:${MONO};color:#11161f;">${expiry.absolute}</span> &nbsp;<span class="t-faint" style="color:#6c727b;">(${expiry.relative})</span></td>
</tr></table><p class="t-muted" style="margin:0 0 6px;font-family:${SANS};font-size:12px;line-height:18px;mso-line-height-rule:exactly;color:#6c727b;">If the button does not work, paste this into your browser:</p>
<p class="link" style="margin:0 0 18px;font-family:${MONO};font-size:12px;line-height:18px;mso-line-height-rule:exactly;color:#00764d;word-break:break-all;"><a href="${confirmUrl}" class="link" style="color:#00764d;text-decoration:underline;">${confirmUrl}</a></p><table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="width:100%;"><tr>
<td class="rule" style="padding:4px 0 20px;border-top:1px solid #e0ded9;font-size:0;line-height:0;">&nbsp;</td></tr><tr>
<td class="t-faint" style="font-family:${SANS};font-size:13px;line-height:21px;mso-line-height-rule:exactly;color:#595e66;">If that was not you, ignore this message. This address is not on the list until the link above is opened, and nothing else is sent to it.</td>
</tr></table>
</td></tr></table>
</td></tr>

<tr><td style="padding:22px 4px 0;"><p class="t-muted" style="margin:0;font-family:${SANS};font-size:12px;line-height:19px;mso-line-height-rule:exactly;color:#6c727b;">Sent by BrewMDM at <a href="${origin}" class="link" style="color:#00764d;text-decoration:none;">${origin}</a>. You are receiving this because this address was entered on our launch-notification form. <a href="${unsubscribeUrl}" class="link" style="color:#00764d;text-decoration:underline;">Unsubscribe</a>.</p></td></tr>

</table>
</td></tr>
</table>
</body>
</html>`;
}
