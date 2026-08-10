/**
 * The one transactional email this site sends: confirm your address.
 *
 * Sent through the Cloudflare Email Service binding, so there is no API key to
 * hold. `EMAIL_FROM` must sit on a domain onboarded with
 * `wrangler email sending enable`, or every send fails E_SENDER_NOT_VERIFIED.
 */

export interface ConfirmationEmail {
  to: string;
  confirmUrl: string;
  unsubscribeUrl: string;
}

export async function sendConfirmationEmail(
  env: Env,
  { to, confirmUrl, unsubscribeUrl }: ConfirmationEmail,
): Promise<void> {
  await env.EMAIL.send({
    to,
    from: { email: env.EMAIL_FROM, name: env.EMAIL_FROM_NAME },
    subject: "Confirm your BrewMDM launch email",
    text: text(confirmUrl, unsubscribeUrl),
    html: html(confirmUrl, unsubscribeUrl),
    headers: {
      // One-click unsubscribe. Gmail and Outlook surface this as a native
      // control, and its absence on a bulk-ish sender is a deliverability
      // penalty in its own right.
      "List-Unsubscribe": `<${unsubscribeUrl}>`,
      "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    },
  });
}

function text(confirmUrl: string, unsubscribeUrl: string): string {
  return [
    "Confirm your email address",
    "",
    "Someone asked to be told when BrewMDM launches, using this address.",
    "Open the link below and we will email you once, on launch day.",
    "",
    confirmUrl,
    "",
    "The link works once and expires in 7 days.",
    "",
    "If that was not you, ignore this email. Nothing is on our list until",
    "the link above is opened, and we will not email this address again.",
    "",
    `Unsubscribe: ${unsubscribeUrl}`,
  ].join("\n");
}

function html(confirmUrl: string, unsubscribeUrl: string): string {
  // Inline styles and a table-free single column: every rule that matters has
  // to survive a mail client stripping the <style> block.
  return `<!doctype html>
<html lang="en">
<body style="margin:0;padding:24px;background:#f7f6f3;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#1c2024">
  <div style="max-width:520px;margin:0 auto;background:#ffffff;border:1px solid #e6e4df;border-radius:12px;padding:32px">
    <h1 style="margin:0 0 16px;font-size:20px;font-weight:600;color:#1c2024">Confirm your email address</h1>
    <p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#3d4450">
      Someone asked to be told when BrewMDM launches, using this address. Confirm below and we will email you once, on launch day.
    </p>
    <p style="margin:0 0 24px">
      <a href="${confirmUrl}" style="display:inline-block;background:#00764d;color:#ffffff;font-size:15px;font-weight:500;text-decoration:none;padding:11px 20px;border-radius:8px">Confirm my email</a>
    </p>
    <p style="margin:0 0 24px;font-size:13px;line-height:1.6;color:#69707d">
      The link works once and expires in 7 days. If the button does not work, paste this into your browser:<br>
      <span style="word-break:break-all;color:#3d4450">${confirmUrl}</span>
    </p>
    <p style="margin:0;padding-top:20px;border-top:1px solid #e6e4df;font-size:12px;line-height:1.6;color:#69707d">
      If that was not you, ignore this email. Nothing is on our list until the link above is opened, and we will not email this address again.
      <a href="${unsubscribeUrl}" style="color:#69707d">Unsubscribe</a>.
    </p>
  </div>
</body>
</html>`;
}
