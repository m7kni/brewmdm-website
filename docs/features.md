---
title: BrewMDM features
description: Apple device management for Mac, iPhone and iPad, with Homebrew management built in.
hide:
  - navigation
  - toc
brew_chrome: true
---

# Features

BrewMDM is a full MDM for Macs, iPhones and iPads that you host yourself. It enrols devices, configures
them, keeps them up to date, delivers their software and shows you their state. On Macs it also manages
Homebrew, through an agent of its own.

What a device accepts depends on its OS version and on how it was enrolled.

BrewMDM is pre-release. There is no public self-host download yet. The release status lives on the
[about page](/about/#self-host-release-status).

## Enrol devices

### Automated Device Enrolment

Macs, iPhones and iPads that belong to your organisation join during Setup Assistant, once you have
assigned them to BrewMDM in Apple Business. You choose the setup screens people see and the minimum OS
version for a Mac.

### Enrolment with a work account

People sign in with a Managed Apple Account in Settings. Personal devices use Apple's User Enrolment,
which limits what an administrator can see. Organisation devices can use Device Enrolment instead.

### Mac enrolment page and profiles

Share a page where people enrol their own Mac, or download a profile and install it on one device.

## Configure devices

### Profiles and declarations

Build or upload configuration profiles and native declarations. BrewMDM checks them against Apple's
published schema for each platform before it sends them. Assign them to groups, and withdraw them when you
no longer need them.

### Declarative Device Management

Devices that support declarations apply them on their own and report their status. BrewMDM shows what you
configured separately from what the device says is active, so a setting that never took effect is visible.

### Software updates

Set how updates behave, and enforce an OS version by a deadline for a group of devices.

### Certificates

Issue certificates to managed devices for services such as Wi-Fi and VPN, from the built-in authority or
your own.

## Secure and recover devices

### Recovery keys and passwords

Hold FileVault recovery keys, Activation Lock bypass codes, Recovery Lock passwords and managed local
administrator passwords. Revealing one is recorded in the audit log.

### Remote actions

Lock, restart, shut down or erase a device. Put a supervised iPhone or iPad into Lost Mode and ask for its
location.

## Deliver software

### App Store apps

Assign apps from Apple Apps and Books to groups of devices, with their licences and their managed
configuration.

### Signed Mac packages

Import a signed package, approve that exact version, and assign it to Macs or groups. BrewMDM checks the
signature against the publishers you trust.

### Self-service

People can ask for software from the BrewMDM app on their Mac: a Homebrew formula, or a signed package you
have offered to their group. You decide which requests need an administrator's approval. Self-service does
not install casks.

## Manage Homebrew

This works on Macs that run the BrewMDM agent: Apple Silicon Macs on macOS 27 or later. The agent enrols
separately from Apple device management, so a Mac can use either or both.

### Fleet inventory

See the formulae and casks installed on each Mac, the versions in use, packages that are out of date,
and the drift between a device and its assigned policy.

### Signed policy and offline enforcement

Policies are signed before an agent accepts them. A Mac keeps enforcing the policy it has already received
while it is away from the network, then reconciles when it returns. BrewMDM updates casks that are already
installed and can remove ones your policy prohibits. It does not install new casks.

### Rings and notifications

Put Macs in canary, early and broad rings, and send a Homebrew change to a small group before the rest
of the fleet. Notify the people responsible by email, Slack or a signed webhook when an update or a
device needs their attention.

## See and control the whole fleet

### Compliance

Check devices against your rules. A missing or old reading is shown as unknown, never as a pass.

### Vulnerability intelligence

When an operator turns on the vulnerability feeds, the Homebrew packages on your Macs are matched to known
vulnerabilities, so you can see which Macs are affected and what to update first.

### SCIM and SSO

Sign in through the identity provider your organisation already uses, and bring in people and groups with
SCIM. Built-in and custom roles decide who can do what.

### Audit trail

Keep an audit trail of policy, device, identity, and administrator actions so an operator can answer
what changed, when, and by whom.

## Not available yet

- **A public release.** You cannot download BrewMDM yet.
- **An iPhone and iPad app.** People cannot browse or request software from an iPhone or iPad with a
  BrewMDM app.
- **Linux.** A Linux agent is in development.
