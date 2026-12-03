---
title: Privacy policy — BrewMDM
description: What the BrewMDM launch list stores, what the website measures, and what the self-hosted agent reports to your own control plane.
hide:
  - navigation
  - toc
brew_chrome: true
---

# Privacy policy

Last updated 3 December 2026.

BrewMDM is made by M7KNI Ltd. This policy covers **this website** — the launch-notification
form on it, and the analytics that count visits. BrewMDM itself is self-hosted: you run it on your
own infrastructure, and nothing it manages reaches us.

## The short version

- We store your email address only if you type it in and confirm it, and only to tell you once,
  when BrewMDM launches.
- [Traks counts visits without cookies](#analytics-and-cookies), even if you decline Google
  Analytics. Google Analytics runs only if you agree. Saying no does not stop the site working.
- We do not sell, rent or share personal data for anyone else's marketing, and we run no
  advertising tags.

## Who is responsible

**M7KNI Ltd** is the data controller. We are registered in England and Wales, company number
**17385187**, at Unit 13 Freeland Park, Wareham Road, Lytchett Matravers, Poole, England, BH16 6FA.

Reach us at [hello@brewmdm.app](mailto:hello@brewmdm.app), or through the
[contact form on m7kni.com](https://m7kni.com/#contact). Both reach the same people, and the
[contact page](/contact/) lists every route including the one for security reports. We are not
required to appoint a Data Protection Officer and have not appointed one — those addresses reach the
people who would answer to one. Messages sent through the m7kni.com form are covered by the
[m7kni.com privacy policy](https://m7kni.com/privacy/).

## The software does not report to M7KNI

BrewMDM is a control plane you host yourself. It has no telemetry, so we never see your fleet, your
Macs, or what is installed on them. The one request the control plane sends us is a certificate
signing request, when it sets up an Apple push certificate through our signing service. That request
carries no fleet data. The next section describes what
the agent reports within the deployment you operate. The remaining sections cover the website.

## Agent data in your deployment

The BrewMDM agent reports to the control plane your organisation runs. That data stays inside the
deployment you operate. The agent reports the following.

- **Homebrew inventory:** four fixed read-only commands report what is installed, details of the
  formulae named in your policy, what is outdated, and the installed Homebrew version. It reports at
  startup and after it detects that the inventory changed.
- **Device facts:** macOS version and build; model, chip, architecture, memory, storage capacity and
  free space; serial number; uptime, last boot time, locale and time zone; installed configuration
  profiles; and security posture. The security posture covers System Integrity Protection, FileVault,
  Gatekeeper, the firewall, Secure Boot, XProtect version, and the privacy grants available to the
  daemon. Device facts are reported at startup and then every six hours after a successful report.
- **Brew command telemetry:** an aggregate of classified `brew` command and argument shapes, with a
  count and last-run time for each category. The user-origin window is sent every five minutes.
- **Endpoint log streaming, if an Owner authorises it:** closed-code records about endpoint activity
  and delivery state. These records do not include a message body, path, origin, credential,
  manifest, package content, identifier, digest, version, or arbitrary attribute.

The agent deliberately does not collect file contents, browsing activity, or keystrokes. It has no
remote shell. Command telemetry does not keep command arguments, command output, package names,
working directories, environment values, or raw command text. An unknown `brew` subcommand is
recorded as `other`; the source text is discarded.

### Command telemetry and the opt-out

Command telemetry uses a closed vocabulary. It records only the generated subcommand and
argument-shape categories, plus aggregate counts and timestamps. It does not capture a command line
for someone to read later.

User-origin command telemetry is enabled by default for a fleet. An Owner can disable it for the
whole fleet. When the agent receives that decision, it closes the local observation point and purges
pending user-origin counters. The agent keeps checking for a later Owner decision, so the same
fleet-wide control can re-enable it without reinstalling the agent. This setting does not change
telemetry for commands BrewMDM runs itself.

## What the launch list stores

- The **email address** you enter.
- **When** you signed up and when you confirmed. If you unsubscribe, these are deleted and only the
  time you unsubscribed is kept, as described below.
- A **consent version**, which records the wording that was next to the button on the day you
  agreed to it.
- Where the signup **came from**, so we know which page was doing the work.
- The **hashes** of your confirmation and unsubscribe links. The links themselves are never stored —
  they exist only in the email we sent you — so a copy of the database does not let anyone confirm
  or unsubscribe an address they do not control.

Your address is not on the list until you open the link in the confirmation email. If you never open
it, the row expires unused and nothing is ever sent to you again.

### What an unsubscribe leaves behind

When you unsubscribe, we delete everything above except your **email address** and **the time you
unsubscribed**. That one small record is kept on purpose, as a suppression record, so that you are
not added to the list again or emailed by mistake. It is never used for anything else. If you later
sign up again with the same address, you get a new confirmation email and are back on the list only
once you open its link; if you do not, the record stays as it was. You can have the record deleted
too, as described under your rights below.

## What we use it for, and why we are allowed to

One email, when BrewMDM launches. We do not sell, share or rent the list, we do not send anything
else to it, and we do not use it to build a profile of you.

The lawful basis is **your consent**, under Article 6(1)(a) of the UK GDPR. You gave it by entering
your address and confirming it, and you can withdraw it at any time. Withdrawing does not affect
anything we did while the consent stood.

## Analytics and cookies

We run **Traks** in our own Cloudflare account to see which pages people use and find broken
links. It does not use cookies and runs whether or not you agree to Google Analytics. It receives
when and which page you visited (including the path of a missing page), the referring address your
browser provides, campaign tags if present, screen width, time spent on the page, and the destination
of outbound link and download clicks. It uses a random ID in your browser's session storage to
count page views in the same visit. Traks processes your IP address and browser information to
estimate your location (down to city level), describe your browser and device, and count visitors
using a code that changes each day. Its analytics records do not store your raw IP address or the
query string from the referring address.

Separately, this site uses **Google Analytics 4** to count visits and see which pages get read.
Cloudflare Zaraz loads it only if you agree. The first time you arrive you are asked; if you
decline, the Google Analytics tag is not loaded.

<button class="brew-button brew-button--quiet" type="button" data-consent-open>Manage cookies</button>

What else is stored in your browser, and why:

- **Your consent choice**, in a cookie named `zaraz-consent`. This one is set whatever you choose,
  because refusing analytics is itself a decision we have to remember — without it you would be
  asked again on every page.
- **An analytics identifier**, but only if you agreed. It is a random value that lets Google count
  two visits by you as one visitor rather than two.
- **A Turnstile token**, briefly, while the bot check on the form runs. Turnstile looks at your IP
  address and browser signals to decide whether a request is automated. It is there so a public form
  cannot be used to send mail to people who did not ask for it.
- **A Cloudflare cookie** that distinguishes real visitors from automated traffic. This is part of
  serving the site securely and is set regardless of your analytics choice.

If you agree to Google Analytics, this is what is sent to Google about the visit:

- **Which page you are on** — the full address, including any campaign tags — and **the page you
  arrived from**, including when that is somebody else's site.
- **Your device and browser**, in broad terms — whether you are on a phone or a computer, which
  browser and operating system, your screen and window size, the language your browser asks for, and
  your time zone. The identifying detail is deliberately stripped on the way out: no device make or
  model, no exact browser or operating-system version, and no list of what is installed.
- **Roughly where you are**, worked out from your IP address. The address is **trimmed before it
  reaches Google**, so this is a general area rather than your connection.
- **The random visitor ID** above, so two visits by you count as one visitor.

**None of Google's advertising features are switched on.** Google Signals, remarketing and ads
personalisation are all off on the analytics property, so a visit here is never associated with your
Google account and is never used to build an advertising profile of you. There are no advertising
cookies and no tracking pixels. The fonts are served from this site rather than a font provider.

## Who else handles it

The site runs entirely on **Cloudflare**, which acts as our processor. Cloudflare hosts the page,
stores the list and the Traks records in our Cloudflare account, sends the confirmation and
unsubscribe emails, and provides the Turnstile bot check on the form.

**Google** receives website analytics data, and only if you agreed to it. Google is a separate
controller for that data and handles it under its own terms.

Both are bound by contract to protect your data to at least the standard set out in this policy and
required by UK data protection law. Nobody else has access.

## Where it goes

The list, the emails and the Traks records stay within Cloudflare's network. If you agree to
Google Analytics, its data is transferred to Google in the **United States**. That transfer relies
on the UK International Data Transfer Addendum to the European Commission's standard contractual
clauses. If you decline Google Analytics, we do not send that data to Google.

## How long we keep it

- **The launch list:** until BrewMDM launches and that email has gone out, or until you unsubscribe,
  whichever comes first. After the launch email the list has done its job and is deleted.
- **After you unsubscribe:** only your email address and the time you unsubscribed, kept as a
  suppression record so you are not re-added or emailed. It is deleted when you ask us to delete it.
- **Unconfirmed signups:** the row expires unused if you never open the confirmation link, and is
  deleted by a job that runs every day.
- **Traks:** the live dashboard copy is pruned after about two days. Traks keeps a separate
  history of visit records with no built-in expiry, so these records can remain until deleted.
- **Google Analytics:** Google keeps event data for **2 months** and user-level data for **14
  months**, after which it is deleted.
- **Your consent choice:** stored in your browser until you clear it or it expires.

## Your rights

Over the personal data we hold about you, you have the right to:

- **be told** what we hold and get a copy of it;
- **have it corrected** if it is wrong;
- **have it deleted**;
- **restrict** or **object to** what we are doing with it;
- **receive it in a portable form**, or have it sent to someone else;
- **withdraw your consent** at any time, for both the list and Google Analytics.

For the list, withdrawal is instant: every email we send carries an **unsubscribe** link, and one
click is enough — you do not have to reply, log in or explain. That click deletes everything except
the suppression record described above. To have that record deleted as well, email
[hello@brewmdm.app](mailto:hello@brewmdm.app) from the address, or tell us which address it is,
and we will delete it within one month. Be aware that once it is deleted we can no longer recognise
the address, so a later signup with it is treated as new. For analytics, use the Manage cookies button above. For anything else, email
[hello@brewmdm.app](mailto:hello@brewmdm.app) or use the
[contact form](https://m7kni.com/#contact). We will respond within one month and we do not charge
for it.

## Decisions, and what you have to give us

We do not make automated decisions about you and we do not profile you. Nothing here is required by
law or by a contract: joining the list is optional, and so is agreeing to Google Analytics. The
only consequence of not joining the list is that we cannot tell you when BrewMDM launches.

## Changes to this policy

If we change what we do with personal data, we will update this page and move the date at the top.
If the change is significant and you are on the list, we will tell you by email before it takes
effect.

## Complaining

If you think we have handled your data badly, you can complain to the
[Information Commissioner's Office](https://ico.org.uk/make-a-complaint/), the UK's data protection
regulator. We would rather you told us first, but you do not have to.
