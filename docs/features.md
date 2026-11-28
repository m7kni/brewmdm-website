---
title: BrewMDM features
description: The capabilities BrewMDM brings to Homebrew across a fleet of Macs.
hide:
  - navigation
  - toc
brew_chrome: true
---

# Features

BrewMDM gives a team one place to manage Homebrew across a fleet of Macs, and to manage the Apple
devices around it, while keeping the control plane on infrastructure the team operates. It does three
jobs. Each one says which devices it covers and how it reaches them: through the BrewMDM agent on a
Mac, or through Apple device management.

BrewMDM is pre-release. There is no public self-host download yet. The release status lives on the
[about page](/about/#self-host-release-status).

## Inventory and manage Homebrew

This works on Macs that run the BrewMDM agent: Apple Silicon Macs on macOS 27 or later.

### Fleet inventory

See the formulae and casks installed on each Mac, the versions in use, packages that are out of date,
and the drift between a device and its assigned policy.

### Signed policy and offline enforcement

Policies are signed before an agent accepts them. An enrolled Mac keeps enforcing the policy it has
already received while it is away from the network, then reconciles when it returns. For casks, only
eligible updates to installed, outdated casks run under policy, and a cask the policy prohibits can be
removed. Cask installation is refused.

### Rings and notifications

Put Macs in canary, early and broad rings, and send a Homebrew change to a small group before the rest
of the fleet. Notify the people responsible by email, Slack or a signed webhook when an update or a
device needs their attention.

### Self-service

Self Service is a Homebrew request from the BrewMDM app on the Mac. A person can install a formula the
policy already allows, or ask for one it does not, with a reason. An administrator approves or rejects
each request. Self Service does not install casks, and requests for signed packages or store apps are
not available yet.

## Configure and update managed Apple devices

This works through Apple device management on enrolled Macs, iPhones and iPads, with or without the
BrewMDM agent. What a device accepts depends on its OS and how it was enrolled.

### Profiles and declarations

Build or upload configuration profiles and declarations, check them against Apple's published schema
for each platform, and assign them to groups or withdraw them.

### Software updates

Enforce the latest applicable Apple OS release for a group of devices, with a deadline.

### Not available yet

- **Signed Mac packages.** A signed package can be sent to a Mac from a URL you supply. A hosted
  package catalogue is not enabled yet.
- **Store apps.** Apple Apps and Books setup is switched off by default and still needs qualification.
- **FileVault key escrow.** FileVault settings can be configured, but key escrow is refused in
  production.
- **Employee enrolment.** A Mac agent enrols through a claim that an administrator approves. A
  reusable enrolment token and an employee enrolment portal are not built yet.
- **Linux.** A Linux agent is in development. It is not available.

## Report fleet state

These apply across the control plane, whichever way a device is managed.

### Vulnerability intelligence

When an operator turns on the vulnerability feeds, Homebrew package inventory from Macs with the agent
is joined to vulnerability information, so an operator can identify affected Macs and decide which
updates need attention first.

### SCIM and SSO

Use SCIM to keep identity records current and SSO to give people access through the identity provider
their organisation already uses.

### Audit trail

Keep an audit trail of policy, device, identity, and administrator actions so an operator can answer
what changed, when, and by whom.
