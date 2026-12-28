---
title: BrewMDM features
description: Apple device management for Mac, iPhone and iPad, with Homebrew management built in.
hide:
  - navigation
  - toc
brew_chrome: true
brew_wide: true
brew_hero_shot: devices
---

# Features

<div class="brew-split" markdown>
<div markdown>

BrewMDM is a full MDM for Macs, iPhones and iPads that you host yourself. It enrols devices, configures
them, keeps them up to date, delivers their software and shows you their state. On Macs it also manages
Homebrew, through an agent of its own.

What a device accepts depends on its OS version and on how it was enrolled.

BrewMDM is pre-release. There is no packaged server installer yet. See the
[about page](/about/#self-host-release-status) for the self-host release status.

</div>
<figure class="brew-shot">
<a class="brew-shot__light" href="/assets/shots/devices-light.webp"><img src="/assets/shots/devices-light.webp" alt="Console device list showing example Macs with their compliance, OS version and last check-in" width="936" height="640" loading="lazy"></a>
<a class="brew-shot__dark" href="/assets/shots/devices-dark.webp"><img src="/assets/shots/devices-dark.webp" alt="Console device list showing example Macs with their compliance, OS version and last check-in" width="936" height="640" loading="lazy"></a>
<figcaption>The BrewMDM console, shown with invented example data.</figcaption>
</figure>
</div>

## What is built so far

The [published server image](https://docs.brewmdm.app/brewmdm-control-plane/guide/self-hosting/compose/)
is for evaluation only. [Linux agent packages](https://github.com/m7kni/brewmdm-linux-agent/releases)
are available for Homebrew inventory only, not general Linux device management.

Last checked on 22 December 2026.

- **✓ Built** means the feature is in BrewMDM's current code. Not every feature has been proven on every
  type of device yet.
- **◐ In progress** means part of it is built, or work has started.
- **○ Planned** means it is still to come.
- **–** means it does not apply, or is not offered on that platform.

<div class="brew-matrix" markdown>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--laptop" aria-hidden="true"></span>Enrolment

| Feature | Mac | iPhone and iPad |
| --- | --- | --- |
| Automated Device Enrolment (ADE) | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Account-driven User Enrolment for personal devices | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Account-driven Device Enrolment | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Enrolment by profile | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Mac enrolment page for employees | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Attested device identity (ACME) | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Enrolment identities from your own certificate authority | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Moving from another MDM in planned waves | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Shared iPad | <span class="brew-plan">–</span> | <span class="brew-status brew-status--warn">◐ In progress</span> |

</div>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--sliders" aria-hidden="true"></span>Configuration

| Feature | Mac | iPhone and iPad |
| --- | --- | --- |
| Configuration profiles, with Apple payloads checked against Apple’s schema | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Declarative Device Management (DDM) | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| DDM status reports and drift | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Wi-Fi and VPN certificates (SCEP and ACME) | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Static and rule-based device groups | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Mac security benchmarks | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Platform SSO during Setup Assistant | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-plan">–</span> |

</div>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--updates" aria-hidden="true"></span>OS updates

| Feature | Mac | iPhone and iPad |
| --- | --- | --- |
| Update deferrals and settings | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Enforced OS version by a deadline | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Apple beta programme choices | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-status brew-status--warn">◐ In progress</span> |

</div>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--shield" aria-hidden="true"></span>Security and remote actions

| Feature | Mac | iPhone and iPad |
| --- | --- | --- |
| Lock, restart and erase | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Lost Mode and location | <span class="brew-plan">–</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Return to Service after an erase | <span class="brew-plan">–</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Activation Lock management | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| FileVault recovery key escrow and rotation | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Recovery Lock and local administrator passwords | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |

</div>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--apps" aria-hidden="true"></span>Apps and software

| Feature | Mac | iPhone and iPad |
| --- | --- | --- |
| App Store apps through Apps and Books | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Managed app configuration | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-status brew-status--ok">✓ Built</span> |
| Optional apps people choose to install | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Signed Mac packages | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Mac self-service app | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| BrewMDM app for iPhone and iPad | <span class="brew-plan">–</span> | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Automatic updates for other Mac apps | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-plan">–</span> |
| Scripts, on demand or on a schedule | <span class="brew-status brew-status--warn">◐ In progress</span> | <span class="brew-plan">–</span> |

</div>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--package" aria-hidden="true"></span>Homebrew

| Feature | Mac | iPhone and iPad |
| --- | --- | --- |
| Formula and cask inventory | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Signed policy, enforced offline | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Brewfiles and advisory version locks | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Staged updates in rings | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |
| Vulnerability matching | <span class="brew-status brew-status--ok">✓ Built</span> | <span class="brew-plan">–</span> |

</div>
<div class="brew-matrix__group" markdown>

### <span class="brew-ico brew-ico--server" aria-hidden="true"></span>Platform and operations

| Feature | Status |
| --- | --- |
| Single sign-on through your identity provider | <span class="brew-status brew-status--ok">✓ Built</span> |
| SCIM users and groups | <span class="brew-status brew-status--ok">✓ Built</span> |
| Built-in and custom roles | <span class="brew-status brew-status--ok">✓ Built</span> |
| Audit log, export and live stream | <span class="brew-status brew-status--ok">✓ Built</span> |
| Email, Slack and signed webhook notifications | <span class="brew-status brew-status--ok">✓ Built</span> |
| OpenTelemetry export | <span class="brew-status brew-status--ok">✓ Built</span> |
| Compliance rules and reports | <span class="brew-status brew-status--ok">✓ Built</span> |
| API with scoped credentials | <span class="brew-status brew-status--ok">✓ Built</span> |
| Configuration from a Git repository | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Terraform and OpenTofu provider | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Running on more than one server | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Homebrew on Linux | <span class="brew-status brew-status--warn">◐ In progress</span> |
| Packaged self-host release | <span class="brew-plan">○ Planned</span> |

</div>
</div>

## Enrol devices

<div class="brew-cards" markdown>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--laptop" aria-hidden="true"></span>Automated Device Enrolment

Macs, iPhones and iPads that belong to your organisation join during Setup Assistant, once you have
assigned them to BrewMDM in Apple Business. You choose the setup screens people see and the minimum OS
version for a Mac.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--user" aria-hidden="true"></span>Enrolment with a work account

People sign in with a Managed Apple Account in Settings. Personal devices use Apple's User Enrolment,
which limits what an administrator can see. Organisation devices can use Device Enrolment instead.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--file" aria-hidden="true"></span>Mac enrolment page and profiles

Share a page where people enrol their own Mac, or download a profile and install it on one device.

</div>
</div>

## Configure devices

<div class="brew-split brew-split--media" markdown>
<div class="brew-cards brew-cards--stack" markdown>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--file" aria-hidden="true"></span>Profiles and declarations

Build or upload configuration profiles and native declarations. BrewMDM checks Apple payloads against Apple's
published schema for each platform before it sends them. Assign them to groups, and withdraw them when you
no longer need them.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--stack" aria-hidden="true"></span>Declarative Device Management

Devices that support declarations apply them on their own and report their status. BrewMDM shows what you
configured separately from what the device says is active, so a setting that never took effect is visible.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--updates" aria-hidden="true"></span>Software updates

Set how updates behave, and enforce an OS version by a deadline for a group of devices.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--certificate" aria-hidden="true"></span>Certificates

Issue certificates to managed devices for services such as Wi-Fi and VPN, from the built-in authority or
your own.

</div>
</div>
<div class="brew-shots" markdown>
<figure class="brew-shot">
<a class="brew-shot__light" href="/assets/shots/library-light.webp"><img src="/assets/shots/library-light.webp" alt="Console configuration list showing example profiles and declarations with their delivery state" width="936" height="640" loading="lazy"></a>
<a class="brew-shot__dark" href="/assets/shots/library-dark.webp"><img src="/assets/shots/library-dark.webp" alt="Console configuration list showing example profiles and declarations with their delivery state" width="936" height="640" loading="lazy"></a>
<figcaption>The BrewMDM console, shown with invented example data.</figcaption>
</figure>
<figure class="brew-shot">
<a class="brew-shot__light" href="/assets/shots/updates-light.webp"><img src="/assets/shots/updates-light.webp" alt="Console OS updates list showing example target versions and deadlines for groups of devices" width="936" height="640" loading="lazy"></a>
<a class="brew-shot__dark" href="/assets/shots/updates-dark.webp"><img src="/assets/shots/updates-dark.webp" alt="Console OS updates list showing example target versions and deadlines for groups of devices" width="936" height="640" loading="lazy"></a>
</figure>
</div>
</div>

## Secure and recover devices

<div class="brew-cards" markdown>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--key" aria-hidden="true"></span>Recovery keys and passwords

Hold FileVault recovery keys, Activation Lock bypass codes, Recovery Lock passwords and managed local
administrator passwords. Revealing one is recorded in the audit log.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--lock" aria-hidden="true"></span>Remote actions

Lock, restart, shut down or erase a device. Put a supervised iPhone or iPad into Lost Mode and ask for its
location.

</div>
</div>

## Deliver software

<div class="brew-cards" markdown>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--store" aria-hidden="true"></span>App Store apps

Assign apps from Apple Apps and Books to groups of devices, with their licences and their managed
configuration.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--package" aria-hidden="true"></span>Signed Mac packages

Import a signed package, approve that exact version, and assign it to Macs or groups. BrewMDM checks the
signature against the publishers you trust.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--hand" aria-hidden="true"></span>Self-service

People can ask for software from the BrewMDM app on their Mac: a Homebrew formula, or a signed package you
have offered to their group. You decide which requests need an administrator's approval. Self-service does
not install casks.

</div>
</div>

## Manage Homebrew

This works on Macs that run the BrewMDM agent: Apple Silicon Macs on macOS 27 or later. The agent enrols
separately from Apple device management, so a Mac can use either or both.

<div class="brew-split brew-split--media" markdown>
<div class="brew-cards brew-cards--stack" markdown>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--stack" aria-hidden="true"></span>Fleet inventory

See the formulae and casks installed on each Mac, the versions in use, packages that are out of date,
and the drift between a device and its assigned policy.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--shield" aria-hidden="true"></span>Signed policy and offline enforcement

Policies are signed before an agent accepts them. A Mac keeps enforcing the policy it has already received
while it is away from the network, then reconciles when it returns. BrewMDM updates casks that are already
installed and can remove ones your policy prohibits. It does not install new casks.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--bell" aria-hidden="true"></span>Rings and notifications

Put Macs in canary, early and broad rings, and send a Homebrew change to a small group before the rest
of the fleet. Notify the people responsible by email, Slack or a signed webhook when an update or a
device needs their attention.

</div>
</div>
<figure class="brew-shot">
<a class="brew-shot__light" href="/assets/shots/packages-light.webp"><img src="/assets/shots/packages-light.webp" alt="Console package inventory showing example formulae, the versions installed and how many Macs are behind" width="936" height="640" loading="lazy"></a>
<a class="brew-shot__dark" href="/assets/shots/packages-dark.webp"><img src="/assets/shots/packages-dark.webp" alt="Console package inventory showing example formulae, the versions installed and how many Macs are behind" width="936" height="640" loading="lazy"></a>
<figcaption>The BrewMDM console, shown with invented example data.</figcaption>
</figure>
</div>

## See and control the whole fleet

<div class="brew-cards" markdown>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--checks" aria-hidden="true"></span>Compliance

Check devices against your rules. A missing or old reading is shown as unknown or stale, never as a pass.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--bug" aria-hidden="true"></span>Vulnerability intelligence

When an operator turns on the vulnerability feeds, the Homebrew packages on your Macs are matched to known
vulnerabilities, so you can see which Macs are affected and what to update first.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--users" aria-hidden="true"></span>SCIM and SSO

Sign in through the identity provider your organisation already uses, and bring in people and groups with
SCIM. Built-in and custom roles decide who can do what.

</div>
<div class="brew-card" markdown>

### <span class="brew-ico brew-ico--history" aria-hidden="true"></span>Audit trail

Keep an audit trail of policy, device, identity, and administrator actions so an operator can answer
what changed, when, and by whom.

</div>
</div>
