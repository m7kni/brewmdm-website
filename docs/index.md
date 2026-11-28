---
title: BrewMDM - fleet-scale Homebrew management, open source
description: BrewMDM is a self-hosted control plane for the Homebrew installs across your Macs.
hide:
  - navigation
  - toc
---

<div class="brew">

<header class="brew-masthead">
<span class="brew-lockup">
<span class="brew-mark">
<svg viewBox="0 0 72 72" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="butt" stroke-linejoin="miter" aria-hidden="true" focusable="false"><rect x="9" y="27" width="28" height="34" rx="3"></rect><path d="M9 34h28"></path><path d="M37 35h5a7 7 0 0 1 0 14h-5"></path><path d="M49 14h14M56 7v14"></path></svg>
</span>
<span class="brew-wordmark">BrewMDM</span>
</span>
<span class="brew-masthead__meta">
<span class="brew-pill">Coming soon</span>
</span>
<span class="brew-eyebrow">Open source · self-hostable</span>
</header>

<div class="brew-band brew-band--hero">
<div class="brew-band__inner">

<h1 class="brew-title">Fleet-scale Homebrew management, open source.</h1>

<p class="brew-lede">A control plane for the Homebrew installs across your Macs. You run the server and database on your own infrastructure.</p>
<p>BrewMDM is pre-release. There is no public self-host download yet.</p>

<div class="brew-fleet">
<div class="brew-fleet__head">
<span class="brew-label">Fleet view</span>
<span class="brew-fleet__count">6 of 248 devices</span>
</div>
<div class="brew-fleet__frame">
<table class="brew-fleet__table">
<thead>
<tr>
<th scope="col">Hostname</th>
<th scope="col" class="brew-col--wide">Assigned user</th>
<th scope="col" class="brew-col--wide">macOS</th>
<th scope="col" class="brew-num">Outdated pkgs</th>
<th scope="col" class="brew-num brew-col--wide">Last check-in</th>
<th scope="col">Compliance</th>
</tr>
</thead>
<tbody>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-eng-0142</td>
<td class="brew-col--wide"><span class="brew-user">D. Okafor</span><span class="brew-team">Engineering</span></td>
<td class="brew-col--wide"><span class="brew-os">15.4</span></td>
<td class="brew-num brew-num--zero">0</td>
<td class="brew-num brew-col--wide">2m</td>
<td><span class="brew-status brew-status--ok"><span aria-hidden="true">■</span> OK</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-eng-0155</td>
<td class="brew-col--wide"><span class="brew-user">T. Brennan</span><span class="brew-team">Engineering</span></td>
<td class="brew-col--wide"><span class="brew-os brew-os--warn">14.7</span></td>
<td class="brew-num"><span class="brew-meterline"><span class="brew-meter brew-meter--warn" data-fill="38" aria-hidden="true"><i></i></span><span class="brew-num--warn">11</span></span></td>
<td class="brew-num brew-col--wide">18m</td>
<td><span class="brew-status brew-status--warn"><span aria-hidden="true">◆</span> WARN</span><span class="brew-status__note">openssl 3.1 EOL</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-des-0209</td>
<td class="brew-col--wide"><span class="brew-user">M. Iyer</span><span class="brew-team">Design</span></td>
<td class="brew-col--wide"><span class="brew-os">15.3</span></td>
<td class="brew-num"><span class="brew-meterline"><span class="brew-meter brew-meter--warn" data-fill="24" aria-hidden="true"><i></i></span><span class="brew-num--warn">7</span></span></td>
<td class="brew-num brew-col--wide">1h 12m</td>
<td><span class="brew-status brew-status--warn"><span aria-hidden="true">◆</span> WARN</span><span class="brew-status__note">FileVault off</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot brew-dot--stale" aria-hidden="true"></span>mac-eng-0161</td>
<td class="brew-col--wide"><span class="brew-user">J. Kowalski</span><span class="brew-team">Engineering</span></td>
<td class="brew-col--wide"><span class="brew-os brew-os--fail">13.6</span></td>
<td class="brew-num"><span class="brew-meterline"><span class="brew-meter brew-meter--fail" data-fill="82" aria-hidden="true"><i></i></span><span class="brew-num--fail">24</span></span></td>
<td class="brew-num brew-col--wide"><span class="brew-seen--fail">3d 04h</span></td>
<td><span class="brew-status brew-status--fail"><span aria-hidden="true">●</span> FAIL</span><span class="brew-status__note">Unmanaged taps</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-sup-0311</td>
<td class="brew-col--wide"><span class="brew-user">A. Nwosu</span><span class="brew-team">Support</span></td>
<td class="brew-col--wide"><span class="brew-os">15.4</span></td>
<td class="brew-num brew-num--zero">0</td>
<td class="brew-num brew-col--wide">1m</td>
<td><span class="brew-status brew-status--ok"><span aria-hidden="true">■</span> OK</span></td>
</tr>
<tr>
<td class="brew-host"><span class="brew-dot" aria-hidden="true"></span>mac-fin-0402</td>
<td class="brew-col--wide"><span class="brew-user">H. Mbeki</span><span class="brew-team">Finance</span></td>
<td class="brew-col--wide"><span class="brew-os brew-os--warn">14.6</span></td>
<td class="brew-num"><span class="brew-meterline"><span class="brew-meter brew-meter--warn" data-fill="48" aria-hidden="true"><i></i></span><span class="brew-num--warn">14</span></span></td>
<td class="brew-num brew-col--wide">2h 41m</td>
<td><span class="brew-status brew-status--warn"><span aria-hidden="true">◆</span> WARN</span><span class="brew-status__note">Casks unsigned</span></td>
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

<p class="brew-section__lede">Three jobs, on hardware you already own. BrewMDM keeps a live picture of the Homebrew packages installed across a fleet of Macs, decides when those packages move, and does both from a control plane you run yourself.</p>

<div class="brew-rows">
<div class="brew-row">
<span class="brew-row__num">01</span>
<h3 class="brew-row__title">One view of every Mac</h3>
<p class="brew-row__body">Inventory every formula and cask across the fleet, and see what drifted.</p>
</div>
<div class="brew-row">
<span class="brew-row__num">02</span>
<h3 class="brew-row__title">Updates on your schedule</h3>
<p class="brew-row__body">Roll updates out when you choose, not whenever someone runs brew upgrade.</p>
</div>
<div class="brew-row">
<span class="brew-row__num">03</span>
<h3 class="brew-row__title">Yours end to end</h3>
<p class="brew-row__body">Built for Apple Silicon, and self-hosted end to end.</p>
</div>
</div>

</div>
</div>

<div class="brew-band">
<div class="brew-band__inner">

<h2 class="brew-section__title">How it works</h2>

<p class="brew-section__lede">A control plane you host, an agent on each Mac, and a versioned protocol between them. Device management can contact the platform services and integrations you configure.</p>

<div class="brew-why">
<span class="brew-label">Why it exists</span>
<p>Homebrew has no fleet story. Every machine upgrades whatever is newest, whenever someone runs brew upgrade. The alternatives are an MDM suite that treats Homebrew as an afterthought, or a pile of scripts nobody owns. BrewMDM starts from Homebrew, on infrastructure you already run.</p>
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
<h3 class="brew-step__title">An agent enrols each Mac</h3>
<p class="brew-step__body">A signed daemon runs on every managed Mac, reports the formulae and casks Homebrew has actually installed, and applies the changes the control plane asks for. It is built for Apple Silicon and for machines that come and go. A laptop that has been shut in a bag for a fortnight reconciles when it reappears rather than falling out of the picture.</p>
</div>
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 03</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M223.68,66.15,135.68,18a15.88,15.88,0,0,0-15.36,0l-88,48.17a16,16,0,0,0-8.32,14v95.64a16,16,0,0,0,8.32,14l88,48.17a15.88,15.88,0,0,0,15.36,0l88-48.17a16,16,0,0,0,8.32-14V80.18A16,16,0,0,0,223.68,66.15ZM128,32l80.34,44-29.77,16.3-80.35-44ZM128,120,47.66,76l33.9-18.56,80.34,44ZM40,90l80,43.78v85.79L40,175.82Zm176,85.78h0l-80,43.79V133.82l32-17.51V152a8,8,0,0,0,16,0V107.55L216,90v85.77Z"></path></svg>
</div>
<h3 class="brew-step__title">Updates move when you say so</h3>
<p class="brew-step__body">Homebrew upgrades whatever is newest whenever somebody runs it, which is fine for one machine and unworkable for a hundred. BrewMDM puts a schedule and an approval in front of that: choose which packages move, choose when, and see which Macs have drifted from what you asked for. Only eligible updates to installed, outdated casks run under policy. Cask installation is refused.</p>
</div>
</div>

</div>
</div>

<div class="brew-band brew-band--surface brew-band--signup" id="brew-notify">
<div class="brew-band__inner brew-signup">

<div class="brew-signup__copy">
<h2>Be the first to know when we launch.</h2>
<p>One email when BrewMDM is ready to install. Nothing else, and your address is not shared.</p>
</div>

<form class="brew-form" id="brew-signup" method="post" action="/api/subscribe">
<div class="brew-form__row">
<label class="brew-sr-only" for="brew-email">Email address</label>
<input class="brew-input" id="brew-email" type="email" name="email" placeholder="you@company.com" autocomplete="email" maxlength="254" required>
<button class="brew-button" type="submit" id="brew-submit">Notify me</button>
</div>
<div class="brew-turnstile cf-turnstile" data-sitekey="0x4AAAAAAEMC--vXWHQ2sld4" data-size="flexible" data-theme="auto" data-appearance="interaction-only"></div>
<p class="brew-consent">By clicking “Notify me”, you agree to receive an email when we launch. You can unsubscribe at any time.</p>
<p class="brew-note brew-note--ok" id="brew-ok" role="status" hidden>
<span class="brew-note__word"><span aria-hidden="true">■</span> OK</span>
<span id="brew-ok-text"></span>
</p>
<p class="brew-note brew-note--error" id="brew-error" role="alert" hidden>
<span class="brew-note__word"><span aria-hidden="true">●</span> FAIL</span>
<span id="brew-error-text"></span>
</p>
</form>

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
<span class="brew-footer__mono">Built for the Mac fleet ahead.</span>
</footer>

</div>
