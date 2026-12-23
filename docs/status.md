---
title: BrewMDM status
description: Public availability information for BrewMDM services.
hide:
  - navigation
  - toc
brew_chrome: true
---

# Status

This page shows whether two public BrewMDM services answer from outside. BrewMDM itself is
self-hosted, so this page says nothing about your own deployment.

## Component availability

| Component | Public status |
| --- | --- |
| Website | <span class="brew-status brew-status--unknown" data-status-component="website">– Unknown</span> |
| Push certificate signing service | <span class="brew-status brew-status--unknown" data-status-component="signing">– Unknown</span> |

<span data-status-read role="status">The current state is read when the page opens, and needs JavaScript.</span>

<button class="brew-button brew-button--quiet" type="button" data-status-pause hidden>Pause updates</button>

Checks run every five minutes from two places outside our network. When they cannot be read, the
status is unknown: this page never shows an earlier result in its place. The same states are at
[/status.json](https://brewmdm.app/status.json).

The signing service is used only when a control plane sets up or renews its Apple push certificate.
Devices that are already enrolled do not depend on it.
