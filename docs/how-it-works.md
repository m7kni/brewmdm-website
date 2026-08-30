---
title: How it works - BrewMDM
description: A control plane you host, an agent on each Mac, and a versioned protocol between them. Nothing about your fleet is sent anywhere else, because there is nowhere else for it to go.
hide:
  - navigation
  - toc
---

<div class="brew">

<header class="brew-masthead">
<a class="brew-lockup" href="/">
<span class="brew-mark">
<svg viewBox="0 0 72 72" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="butt" stroke-linejoin="miter" aria-hidden="true" focusable="false"><rect x="9" y="27" width="28" height="34" rx="3"></rect><path d="M9 34h28"></path><path d="M37 35h5a7 7 0 0 1 0 14h-5"></path><path d="M49 14h14M56 7v14"></path></svg>
</span>
<span class="brew-wordmark">BrewMDM</span>
</a>
<span class="brew-masthead__meta">
<span class="brew-pill">Coming soon</span>
<a class="brew-masthead__cta" href="/#brew-notify">Get notified</a>
</span>
<span class="brew-eyebrow">Open source · self-hostable</span>
</header>

<div class="brew-band brew-band--hero">
<div class="brew-band__inner">

<h1 class="brew-title">How it works</h1>

<p class="brew-lede">A control plane you host, an agent on each Mac, and a versioned protocol between them. Nothing about your fleet is sent anywhere else, because there is nowhere else for it to go.</p>

<div class="brew-why">
<span class="brew-label">Why it exists</span>
<p>Homebrew has no fleet story. Every machine upgrades whatever is newest, whenever someone runs brew upgrade. The alternatives are an MDM suite that treats Homebrew as an afterthought, or a pile of scripts nobody owns. BrewMDM is the narrow tool. One job, on infrastructure you already run.</p>
</div>

<div class="brew-steps">
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 01</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M117.31,134l-72,64a8,8,0,1,1-10.63-12L100,128,34.69,70A8,8,0,1,1,45.32,58l72,64a8,8,0,0,1,0,12ZM216,184H120a8,8,0,0,0,0,16h96a8,8,0,0,0,0-16Z"></path></svg>
</div>
<h2 class="brew-step__title">You run the control plane</h2>
<p class="brew-step__body">The server and its console are yours to deploy: a container and a Postgres database on infrastructure you already operate. It is multi-tenant, so one deployment can hold several estates apart. There is no hosted tier to sign up for, no licence check to phone home, and no telemetry: the software has nothing to report back to us, so a fleet inventory never leaves the network you put it on.</p>
</div>
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 02</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M208,40H48A24,24,0,0,0,24,64V176a24,24,0,0,0,24,24h72v16H96a8,8,0,0,0,0,16h64a8,8,0,0,0,0-16H136V200h72a24,24,0,0,0,24-24V64A24,24,0,0,0,208,40ZM48,56H208a8,8,0,0,1,8,8v80H40V64A8,8,0,0,1,48,56ZM208,184H48a8,8,0,0,1-8-8V160H216v16A8,8,0,0,1,208,184Z"></path></svg>
</div>
<h2 class="brew-step__title">An agent enrols each Mac</h2>
<p class="brew-step__body">A signed daemon runs on every managed Mac, reports the formulae and casks Homebrew has actually installed, and applies the changes the control plane asks for. It is built for Apple Silicon and for machines that come and go. A laptop that has been shut in a bag for a fortnight reconciles when it reappears rather than falling out of the picture.</p>
</div>
<div class="brew-step">
<div class="brew-step__head">
<span class="brew-label">Step 03</span>
<span class="brew-step__tick" aria-hidden="true"></span>
<svg class="brew-step__icon" viewBox="0 0 256 256" aria-hidden="true" focusable="false"><path d="M223.68,66.15,135.68,18a15.88,15.88,0,0,0-15.36,0l-88,48.17a16,16,0,0,0-8.32,14v95.64a16,16,0,0,0,8.32,14l88,48.17a15.88,15.88,0,0,0,15.36,0l88-48.17a16,16,0,0,0,8.32-14V80.18A16,16,0,0,0,223.68,66.15ZM128,32l80.34,44-29.77,16.3-80.35-44ZM128,120,47.66,76l33.9-18.56,80.34,44ZM40,90l80,43.78v85.79L40,175.82Zm176,85.78h0l-80,43.79V133.82l32-17.51V152a8,8,0,0,0,16,0V107.55L216,90v85.77Z"></path></svg>
</div>
<h2 class="brew-step__title">Updates move when you say so</h2>
<p class="brew-step__body">Homebrew upgrades whatever is newest whenever somebody runs it, which is fine for one machine and unworkable for a hundred. BrewMDM puts a schedule and an approval in front of that: choose which packages move, choose when, and see which Macs have drifted from what you asked for. Cask installs and upgrades fail closed, so a package that cannot be applied cleanly is reported rather than half-applied.</p>
</div>
</div>

</div>
</div>

<footer class="brew-footer">
<span>© BrewMDM</span>
<span class="brew-footer__links">
<a href="/">Home</a>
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
