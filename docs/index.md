---
title: BrewMDM — coming soon
description: BrewMDM is a self-hosted control plane for the Homebrew installs across your Macs.
hide:
  - navigation
  - toc
---

<div class="brew">
<div class="brew-glow" aria-hidden="true"></div>

<div class="brew-main">

<div class="brew-masthead">
<div class="brew-lockup">
<span class="brew-mark">
<svg viewBox="0 0 72 72" aria-hidden="true" focusable="false">
<path d="M18 23h36v29.5A9.5 9.5 0 0 1 44.5 62h-17A9.5 9.5 0 0 1 18 52.5Z"></path>
<path d="M25 17h22"></path>
<path d="M29 11h14"></path>
<path d="M54 31h3.5a7.5 7.5 0 0 1 0 15H54"></path>
<path d="M36 30v18"></path>
<path d="M30 36h12"></path>
</svg>
</span>
<span class="brew-wordmark">BrewMDM</span>
</div>
<span class="brew-pill">Coming soon</span>
</div>

<p class="brew-eyebrow">
<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"></path><path d="M14 2v5a1 1 0 0 0 1 1h5"></path><path d="M10 12.5 8 15l2 2.5"></path><path d="m14 12.5 2 2.5-2 2.5"></path></svg>
Open source · self-hostable
</p>

<h1 class="brew-title">Fleet-scale Homebrew management, open source.</h1>

<p class="brew-lede">A control plane for the Homebrew installs across your Macs. Run it on your own infrastructure; nothing leaves it.</p>

<div class="brew-swatches" aria-hidden="true"><i></i><i></i><i></i><i></i></div>

<div class="brew-section">
<h2 class="brew-section__title">What BrewMDM does</h2>
<p class="brew-section__lede">Three jobs, on hardware you already own. BrewMDM keeps a live picture of the Homebrew packages installed across a fleet of Macs, decides when those packages move, and does both from a control plane you run yourself.</p>
</div>

<div class="brew-features">

<div class="brew-feature">
<span class="brew-tile">
<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"></path><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"></path><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"></path></svg>
</span>
<h3>One view of every Mac</h3>
<p>Inventory every formula and cask across the fleet, and see what drifted.</p>
</div>

<div class="brew-feature">
<span class="brew-tile brew-tile--chart">
<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"></path><path d="M21 3v5h-5"></path><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"></path><path d="M8 16H3v5"></path></svg>
</span>
<h3>Updates on your schedule</h3>
<p>Roll updates out when you choose, not whenever someone runs brew upgrade.</p>
</div>

<div class="brew-feature">
<span class="brew-tile brew-tile--product">
<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect width="20" height="8" x="2" y="2" rx="2" ry="2"></rect><rect width="20" height="8" x="2" y="14" rx="2" ry="2"></rect><line x1="6" x2="6.01" y1="6" y2="6"></line><line x1="6" x2="6.01" y1="18" y2="18"></line></svg>
</span>
<h3>Yours end to end</h3>
<p>Multi-tenant, built for Apple Silicon, and self-hosted end to end.</p>
</div>

</div>

<div class="brew-section">
<h2 class="brew-section__title">How it works</h2>
<p class="brew-section__lede">A control plane you host, an agent on each Mac, and a versioned protocol between them. Nothing about your fleet is sent anywhere else, because there is nowhere else for it to go.</p>
</div>

<div class="brew-detail">

<div class="brew-detail__item">
<h3>You run the control plane</h3>
<p>The server and its console are yours to deploy — a container and a Postgres database on infrastructure you already operate. It is multi-tenant, so one deployment can hold several estates apart. There is no hosted tier to sign up for, no licence check to phone home, and no telemetry: the software has nothing to report back to us, so a fleet inventory never leaves the network you put it on.</p>
</div>

<div class="brew-detail__item">
<h3>An agent enrols each Mac</h3>
<p>A signed daemon runs on every managed Mac, reports the formulae and casks Homebrew has actually installed, and applies the changes the control plane asks for. It is built for Apple Silicon and for machines that come and go — a laptop that has been shut in a bag for a fortnight reconciles when it reappears rather than falling out of the picture.</p>
</div>

<div class="brew-detail__item">
<h3>Updates move when you say so</h3>
<p>Homebrew upgrades whatever is newest whenever somebody runs it, which is fine for one machine and unworkable for a hundred. BrewMDM puts a schedule and an approval in front of that: choose which packages move, choose when, and see which Macs have drifted from what you asked for. Cask installs and upgrades fail closed, so a package that cannot be applied cleanly is reported rather than half-applied.</p>
</div>

</div>

<div class="brew-signup" id="brew-notify">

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
<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M21.801 10A10 10 0 1 1 17 3.335"></path><path d="m9 11 3 3L22 4"></path></svg>
<span id="brew-ok-text"></span>
</p>
<p class="brew-note brew-note--error" id="brew-error" role="alert" hidden>
<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="10"></circle><line x1="12" x2="12" y1="8" y2="12"></line><line x1="12" x2="12.01" y1="16" y2="16"></line></svg>
<span id="brew-error-text"></span>
</p>
</form>

</div>

</div>

<footer class="brew-footer">
<span>© BrewMDM</span>
<a href="/about/">About</a>
<a href="/contact/">Contact</a>
<a href="/privacy/">Privacy</a>
<!-- The Zaraz consent modal auto-shows once and never again, so this is the only
     route back to the choice. The privacy policy points at it by name; removing it
     leaves nobody a way to withdraw consent. Guarded because Zaraz loads
     asynchronously and a blocker can stop it arriving at all. -->
<button class="brew-footer__button" type="button" data-consent-open>Manage cookies</button>
<span class="brew-footer__mono">Built for the Mac fleet ahead.</span>
</footer>
</div>
