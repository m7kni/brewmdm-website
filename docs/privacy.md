---
title: Privacy policy — BrewMDM
description: What the BrewMDM website measures, and what the self-hosted agent reports to your own control plane.
hide:
  - navigation
  - toc
brew_chrome: true
---

# Privacy policy

Last updated 7 December 2026.

BrewMDM is made by M7KNI Ltd. This policy covers **this website** and the analytics that
count visits. BrewMDM itself is self-hosted: you run it on your
own infrastructure, and nothing it manages reaches us.

## The short version

<div class="brew-cards brew-cards--three" markdown>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--cloudoff" aria-hidden="true"></span>

BrewMDM sends no telemetry to M7KNI: we get no usage data, and we never see your fleet.

</div>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--hand" aria-hidden="true"></span>

[Google Analytics](#analytics-and-cookies) runs only if you agree. Saying no does not stop the
site working.

</div>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--prohibit" aria-hidden="true"></span>

We do not sell, rent or share personal data for anyone else's marketing, and we run no
advertising tags.

</div>
</div>

<div class="brew-jump" markdown>

- [The software](#the-software-does-not-report-to-m7kni)
- [Agent data](#agent-data-in-your-deployment)
- [Analytics and cookies](#analytics-and-cookies)
- [Who else handles it](#who-else-handles-it)
- [How long we keep it](#how-long-we-keep-it)
- [Your rights](#your-rights)
- [Complaining](#complaining)

</div>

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

BrewMDM is a control plane you host yourself. It sends no telemetry to M7KNI: we get no usage data,
and we never see your fleet, your Macs, or what is installed on them. The one request the control
plane sends us is a certificate signing request, when it sets up an Apple push certificate through
our signing service. That request carries no fleet data. The next section describes what the agent
reports within the deployment you operate. The remaining sections cover the website.

## Agent data in your deployment

The BrewMDM agent reports to the control plane your organisation runs. That data stays inside the
deployment you operate. These are the main things it reports.

- **Homebrew inventory:** four fixed read-only commands report what is installed, details of the
  formulae named in your policy, what is outdated, and the installed Homebrew version. It also
  reports which formulae depend on which. It reports at startup and after it detects that the
  inventory changed.
- **Device facts:** macOS version and build; model, chip, architecture, memory, storage capacity and
  free space; serial number; uptime, last boot time, locale and time zone; installed configuration
  profiles; whether Apple's Command Line Tools are installed; and security settings. Those settings
  are System Integrity Protection, FileVault, Gatekeeper, the firewall, Secure Boot, the XProtect
  version, and whether the agent has Full Disk Access and App Management permission. Device facts are
  reported at startup and then every six hours after a successful report.
- **Counts of `brew` commands:** how often each kind of `brew` command ran, and when it last ran.
  This covers commands that BrewMDM runs and commands that people run themselves. Counts of commands
  people run themselves are sent every five minutes.
- **Results of work your administrators set up:** the results and printed output of scripts and other
  operations, custom attribute values, and, for app updates you manage, whether an app is running and
  how far its update has got.
- **Diagnostic logs, if an Owner turns them on:** for a limited time, records of what the BrewMDM
  agent itself did and whether delivery worked. Each record is made of codes from a fixed list, with a
  time. It holds no message text, file path, web address, credential, manifest, package content,
  identifier, checksum, version or other free-form field.

The agent deliberately does not collect file contents, browsing activity, or keystrokes. It has no
remote shell. Scripts that your administrators write are separate: their output goes to your control
plane, so it holds whatever the script prints.

### Counting `brew` commands, and the opt-out

The agent sorts each command into a kind from a fixed list: the subcommand, such as `install`, and
the general form of what followed it. It keeps that kind, a count and a time. It does not keep the
command as typed, its arguments or output, package names, working directories or environment values.
A subcommand it does not recognise is counted as `other`, and what was typed is discarded.

Counting the commands that people run themselves is on by default for the whole fleet. An Owner (the
highest console role in your deployment) can turn it off for every Mac at once. When an agent
receives that decision, it stops watching for those commands and deletes the counts it has not yet
sent. It keeps checking, so an Owner can turn counting back on without reinstalling the agent. The
opt-out does not stop BrewMDM counting the commands it runs itself.

## Analytics and cookies

This site uses **Google Analytics 4** to count visits and see which pages get read.
Cloudflare Zaraz loads it only if you agree. The first time you arrive you are asked; if you
decline, the Google Analytics tag is not loaded.

<button class="brew-button brew-button--quiet" type="button" data-consent-open>Manage cookies</button>

What else is stored in your browser, and why:

- **Your consent choice**, in a cookie named `zaraz-consent`. This one is set whatever you choose,
  because refusing analytics is itself a decision we have to remember — without it you would be
  asked again on every page.
- **An analytics identifier**, but only if you agreed. It is a random value that lets Google count
  two visits by you as one visitor rather than two.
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

The site runs entirely on **Cloudflare**, which acts as our processor. Cloudflare hosts the page.

**Google** receives website analytics data, and only if you agreed to it. Google is a separate
controller for that data and handles it under its own terms.

Both are bound by contract to protect your data to at least the standard set out in this policy and
required by UK data protection law. Nobody else has access.

## Where it goes

If you agree to Google Analytics, its data is transferred to Google in the **United States**. That transfer relies
on the UK International Data Transfer Addendum to the European Commission's standard contractual
clauses. If you decline Google Analytics, we do not send that data to Google.

## How long we keep it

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
- **withdraw your consent** at any time, for Google Analytics.

To withdraw consent for analytics, use the Manage cookies button above. For anything else, email
[hello@brewmdm.app](mailto:hello@brewmdm.app) or use the
[contact form](https://m7kni.com/#contact). We will respond within one month and we do not charge
for it.

## Decisions, and what you have to give us

We do not make automated decisions about you and we do not profile you. Nothing here is required by
law or by a contract: agreeing to Google Analytics is optional.

## Changes to this policy

If we change what we do with personal data, we will update this page and move the date at the top.

## Complaining

If you think we have handled your data badly, you can complain to the
[Information Commissioner's Office](https://ico.org.uk/make-a-complaint/), the UK's data protection
regulator. We would rather you told us first, but you do not have to.
