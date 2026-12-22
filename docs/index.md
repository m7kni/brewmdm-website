---
title: BrewMDM - open-source Apple device management
description: BrewMDM is an open-source, self-hosted MDM for Mac, iPhone and iPad, with Homebrew management built in.
hide:
  - navigation
  - toc
---

<div class="brew">

<header class="brew-masthead">
<span class="brew-lockup">
<img class="brew-mark" src="/assets/brand/mark-dark.svg" alt="" width="32" height="32">
<span class="brew-wordmark">BrewMDM</span>
</span>
<nav class="brew-nav" aria-label="Main">
<a href="/features/">Features</a>
<a href="/changelog/">Changelog</a>
<a href="/status/">Status</a>
<a href="/about/">About</a>
<a href="/contact/">Contact</a>
<a href="https://docs.brewmdm.app/">Docs</a>
</nav>
</header>

<div class="brew-hero">

<div class="brew-intro">
<div class="brew-eyebrow"><span class="brew-pill">Coming soon</span> Open source · self-hostable</div>
<h1 class="brew-title">Apple device management you run yourself.</h1>

<p class="brew-lede">An open-source MDM for Mac, iPhone and iPad, built on Declarative Device Management, with Homebrew management built in. The server and database run on your own infrastructure.</p>
<p>BrewMDM is pre-release. There is no public self-host download yet.</p>

<a class="brew-button" href="/features/">Features <svg class="brew-icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M221.66,133.66l-72,72a8,8,0,0,1-11.32-11.32L196.69,136H40a8,8,0,0,1,0-16H196.69L138.34,61.66a8,8,0,0,1,11.32-11.32l72,72A8,8,0,0,1,221.66,133.66Z"></path></svg></a>
</div>
<img class="brew-art" src="/assets/brand/constellation.svg" alt="" width="500" height="460">
</div>

<div class="brew-band brew-band--data">
<div class="brew-band__inner">
<div class="brew-fleet">
<div class="brew-fleet__head">
<span class="brew-label">Example fleet view</span>
<span class="brew-fleet__count">6 of 248 devices</span>
</div>
<div class="brew-fleet__frame">
<table class="brew-fleet__table">
<thead>
<tr>
<th scope="col">Device</th>
<th scope="col" class="brew-col--wide">Assigned user</th>
<th scope="col" class="brew-col--wide">OS</th>
<th scope="col" class="brew-num">Outdated Homebrew</th>
<th scope="col" class="brew-num brew-col--wide">Last check-in</th>
<th scope="col">Compliance</th>
</tr>
</thead>
<tbody>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-eng-0142</td>
<td class="brew-col--wide"><span class="brew-user">D. Okafor</span><span class="brew-team">Engineering</span></td>
<td class="brew-col--wide"><span class="brew-os">macOS 27.3</span></td>
<td class="brew-num brew-num--zero">0</td>
<td class="brew-num brew-col--wide">2m</td>
<td><span class="brew-status brew-status--ok"><span aria-hidden="true">■</span> OK</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>iphone-fld-0087</td>
<td class="brew-col--wide"><span class="brew-user">M. Iyer</span><span class="brew-team">Field</span></td>
<td class="brew-col--wide"><span class="brew-os">iOS 27.3</span></td>
<td class="brew-num brew-num--zero">n/a</td>
<td class="brew-num brew-col--wide">4m</td>
<td><span class="brew-status brew-status--ok"><span aria-hidden="true">■</span> OK</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-eng-0155</td>
<td class="brew-col--wide"><span class="brew-user">T. Brennan</span><span class="brew-team">Engineering</span></td>
<td class="brew-col--wide"><span class="brew-os brew-os--warn">macOS 27.2</span></td>
<td class="brew-num"><span class="brew-meterline"><span class="brew-meter brew-meter--warn" data-fill="38" aria-hidden="true"><i></i></span><span class="brew-num--warn">11</span></span></td>
<td class="brew-num brew-col--wide">18m</td>
<td><span class="brew-status brew-status--warn"><span aria-hidden="true">◆</span> WARN</span><span class="brew-status__note">OS update due</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot brew-dot--stale" aria-hidden="true"></span>ipad-ret-0031</td>
<td class="brew-col--wide"><span class="brew-user">A. Nwosu</span><span class="brew-team">Retail</span></td>
<td class="brew-col--wide"><span class="brew-os brew-os--fail">iPadOS 27.1</span></td>
<td class="brew-num brew-num--zero">n/a</td>
<td class="brew-num brew-col--wide"><span class="brew-seen--fail">3d 04h</span></td>
<td><span class="brew-status brew-status--fail"><span aria-hidden="true">●</span> FAIL</span><span class="brew-status__note">Update deadline missed</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-fin-0402</td>
<td class="brew-col--wide"><span class="brew-user">H. Mbeki</span><span class="brew-team">Finance</span></td>
<td class="brew-col--wide"><span class="brew-os">macOS 27.3</span></td>
<td class="brew-num"><span class="brew-meterline"><span class="brew-meter brew-meter--warn" data-fill="48" aria-hidden="true"><i></i></span><span class="brew-num--warn">14</span></span></td>
<td class="brew-num brew-col--wide">1h 12m</td>
<td><span class="brew-status brew-status--warn"><span aria-hidden="true">◆</span> WARN</span><span class="brew-status__note">FileVault off</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-sup-0311</td>
<td class="brew-col--wide"><span class="brew-user">J. Kowalski</span><span class="brew-team">Support</span></td>
<td class="brew-col--wide"><span class="brew-os">macOS 27.3</span></td>
<td class="brew-num brew-num--zero">0</td>
<td class="brew-num brew-col--wide">1m</td>
<td><span class="brew-status brew-status--ok"><span aria-hidden="true">■</span> OK</span></td>
</tr>
</tbody>
</table>
</div>
</div>

</div>
</div>

<div class="brew-band brew-band--surface">
<div class="brew-band__inner">

<h2 class="brew-section__title">What BrewMDM does</h2>

<p class="brew-section__lede">BrewMDM enrols, configures, updates and reports on the Apple devices your organisation runs. On Macs it goes further and manages Homebrew too, which most device management leaves alone.</p>

<div class="brew-rows">
<div class="brew-row">
<span class="brew-row__num">01</span>
<h3 class="brew-row__title">Enrol every device</h3>
<p class="brew-row__body">Bring in organisation-owned Macs, iPhones and iPads through Automated Device Enrolment. Let people enrol their own devices with a work account.</p>
</div>
<div class="brew-row">
<span class="brew-row__num">02</span>
<h3 class="brew-row__title">Configure them declaratively</h3>
<p class="brew-row__body">Send profiles and native declarations, checked against Apple’s schema first. See what each device reports back, not only what you sent.</p>
</div>
<div class="brew-row">
<span class="brew-row__num">03</span>
<h3 class="brew-row__title">Keep them current and secure</h3>
<p class="brew-row__body">Enforce OS updates by a deadline, hold FileVault recovery keys, and lock, locate or erase a lost device.</p>
</div>
<div class="brew-row">
<span class="brew-row__num">04</span>
<h3 class="brew-row__title">Deliver software</h3>
<p class="brew-row__body">Assign App Store apps and signed Mac packages to groups, or offer them for people to install when they need them.</p>
</div>
<div class="brew-row">
<span class="brew-row__num">05</span>
<h3 class="brew-row__title">Manage Homebrew properly</h3>
<p class="brew-row__body">See every formula and cask across your Macs, set what is allowed, and roll updates out on your schedule.</p>
</div>
</div>

</div>
</div>

<div class="brew-band">
<div class="brew-band__inner">

<h2 class="brew-section__title">How it works</h2>

<p class="brew-section__lede">You host one control plane. Macs, iPhones and iPads talk to it through the device management built into Apple’s operating systems. Macs can also run the BrewMDM agent, which adds Homebrew.</p>

<div class="brew-why">
<span class="brew-label">Why it exists</span>
<p>BrewMDM started with one gap: Homebrew has no fleet story, and device management treats it as an afterthought. Closing that gap properly meant managing the whole Mac, and then the iPhones and iPads beside it. The result is one open-source MDM that covers all of them, on infrastructure you control.</p>
</div>

<div class="brew-steps">
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 01</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M117.31,134l-72,64a8,8,0,1,1-10.63-12L100,128,34.69,70A8,8,0,1,1,45.32,58l72,64a8,8,0,0,1,0,12ZM216,184H120a8,8,0,0,0,0,16h96a8,8,0,0,0,0-16Z"></path></svg>
</div>
<h3 class="brew-step__title">You run the control plane</h3>
<p class="brew-step__body">The server and its console are yours to deploy: a container and a Postgres database on infrastructure you already operate. There is no hosted tier to sign up for and no telemetry, and fleet data is not reported to us. The one request the control plane sends us is a certificate signing request when it sets up an Apple push certificate. Other outbound connections go to the platform services and integrations you configure, such as Apple's device management services, vulnerability feeds or a webhook you choose.</p>
</div>
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 02</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M208,40H48A24,24,0,0,0,24,64V176a24,24,0,0,0,24,24h72v16H96a8,8,0,0,0,0,16h64a8,8,0,0,0,0-16H136V200h72a24,24,0,0,0,24-24V64A24,24,0,0,0,208,40ZM48,56H208a8,8,0,0,1,8,8v80H40V64A8,8,0,0,1,48,56ZM208,184H48a8,8,0,0,1-8-8V160H216v16A8,8,0,0,1,208,184Z"></path></svg>
</div>
<h3 class="brew-step__title">Your devices enrol</h3>
<p class="brew-step__body">Devices assigned to you in Apple Business join during Setup Assistant. Others join with a work account, from an enrolment page on the Mac, or with a profile. To manage Homebrew on an Apple Silicon Mac, add the signed BrewMDM agent. A laptop that has been shut in a bag for a fortnight catches up when it reappears.</p>
</div>
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 03</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M223.68,66.15,135.68,18a15.88,15.88,0,0,0-15.36,0l-88,48.17a16,16,0,0,0-8.32,14v95.64a16,16,0,0,0,8.32,14l88,48.17a15.88,15.88,0,0,0,15.36,0l88-48.17a16,16,0,0,0,8.32-14V80.18A16,16,0,0,0,223.68,66.15ZM128,32l80.34,44-29.77,16.3-80.35-44ZM128,120,47.66,76l33.9-18.56,80.34,44ZM40,90l80,43.78v85.79L40,175.82Zm176,85.78h0l-80,43.79V133.82l32-17.51V152a8,8,0,0,0,16,0V107.55L216,90v85.77Z"></path></svg>
</div>
<h3 class="brew-step__title">You set the rules, devices report back</h3>
<p class="brew-step__body">Assign configuration, apps, OS updates and Homebrew policy to groups. Devices that support Declarative Device Management apply their declarations themselves and report their status. BrewMDM keeps what you asked for apart from what each device has reported, so you can see which ones have drifted.</p>
</div>
</div>

</div>
</div>

<footer class="brew-footer">
<span>© BrewMDM</span>
<span class="brew-footer__links">
<a href="/features/">Features</a>
<a href="/changelog/">Changelog</a>
<a href="/status/">Status</a>
<a href="https://docs.brewmdm.app/">Docs</a>
<a href="/about/">About</a>
<a href="/contact/">Contact</a>
<a href="/privacy/">Privacy</a>
<!-- The Zaraz consent modal auto-shows once and never again, so this is the only
     route back to the choice. The privacy policy points at it by name; removing it
     leaves nobody a way to withdraw consent. Guarded because Zaraz loads
     asynchronously and a blocker can stop it arriving at all. -->
<button class="brew-footer__button" type="button" data-consent-open>Manage cookies</button>
</span>
<span class="brew-footer__mono">Built for the Apple fleet ahead.</span>
</footer>

</div>
