---
title: BrewMDM changelog
description: How BrewMDM got here, month by month.
hide:
  - navigation
  - toc
brew_chrome: true
---

# Changelog

The main steps in BrewMDM, newest first. BrewMDM is still pre-release, so these are changes to its
source rather than releases you can install. What works today, and what is still in progress, is on the
[features page](/features/).

## December 2026 - into people's hands

- **Sign-in.** The console now requires your organisation's sign-in, and asks again in place for
  sensitive actions.
- **Enrolment.** People can enrol their own Macs from a sign-in page, or enrol with a work account on Mac,
  iPhone and iPad.
- **Apps.** Managed app configuration and a wider signed package catalogue.
- **Devices.** Return to Service for iPhone and iPad, managed Activation Lock, and device identities
  backed by Apple attestation.
- **Reporting.** Scheduled email reports, compliance exports and a triage view of the fleet.
- **Apple releases.** Support for Apple's 27.3 releases.
- **Protocol.** The agent protocol reached version 1.0, with further versions through the month.
- **Started, not finished.** Moving from another MDM in planned waves, scripts, optional apps people choose to
  install, an app for iPhone and iPad, Homebrew on Linux, a Terraform and OpenTofu provider, and running on more than one server.

## November 2026 - compliance and everyday administration

- **One device list** for Macs, iPhones and iPads, however they enrolled, in a reorganised console.
- **Setup Assistant.** A managed local administrator on new Macs, a minimum macOS version at enrolment, and
  control over when a Mac is released to its user.
- **Software.** Signed Mac packages delivered from the console, and self-service requests.
- **Compliance.** Your own check policies, groups built from rules, and remediation deadlines.
- **Access and audit.** Custom roles, a continuous audit log stream and Microsoft Teams notifications.
- **Apple Business.** A connection for reading and assigning devices.

## October 2026 - securing and recovering devices

- **Automated Device Enrolment** for organisation-owned devices.
- **Configuration builder** for profiles and declarations, with a view of what each device ends up with.
- **OS updates.** Enforce the latest eligible version by a deadline.
- **Recovery.** Lock and erase, Lost Mode, Recovery Lock passwords and Activation Lock bypass codes.
- **Compliance.** Posture checks for Macs, iPhones and iPads.
- **Configuration as code.** Export the fleet's configuration and apply changes from a file.

## September 2026 - from Homebrew manager to MDM

- **Apple device management.** Device identities, commands, inventory and app delivery.
- **Declarative Device Management**, with declarations and device status.
- **Pre-authorised enrolment** and FileVault recovery key escrow.
- **A redesigned console.**
- **Website.** Added the [features page](/features/), this changelog and the [status page](/status/), with links to
  the public documentation.

## August 2026 - Homebrew across a fleet

- **The beginning.** A self-hosted control plane, a Mac agent and a shared protocol between them.
- **Homebrew.** Fleet inventory, policy, Brewfiles, licences and vulnerability matching.
- **Operations.** Maintenance windows, staged agent updates and remote Homebrew commands.
- **Integration.** SCIM, notifications, API tokens and OpenTelemetry export.
