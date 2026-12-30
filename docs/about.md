---
title: About BrewMDM — who makes it and why
description: BrewMDM is an open-source, self-hosted MDM for Mac, iPhone and iPad, made by M7KNI Ltd in Poole, England.
hide:
  - navigation
  - toc
brew_chrome: true
brew_wide: true
brew_hero_shot: packages
---

# About BrewMDM

BrewMDM is an MDM for Macs, iPhones and iPads that you run on your own infrastructure. It enrols devices,
configures them, keeps them up to date and delivers their software, using Apple's device management and
Declarative Device Management. On Macs it also manages Homebrew.

## Why it exists

<div class="brew-split" markdown>
<div markdown>

BrewMDM started with Homebrew. Homebrew is how most Mac software gets installed by the people who build
software on Macs, and it has no fleet story. Every machine upgrades whatever is newest, whenever somebody
happens to run `brew upgrade`. That is right for one laptop and unworkable for a hundred: two engineers on
the same team end up on different versions of the same toolchain, and nobody can say what is installed
across the estate without asking each person.

Managing Homebrew well turned out to need the rest of the Mac too: how it was enrolled, how it is
configured, which OS it runs and whether its disk is encrypted. The same organisation usually has iPhones
and iPads to look after as well. So BrewMDM grew into a full MDM, and kept Homebrew as a first-class part of
it instead of an afterthought.

</div>
<figure class="brew-shot">
<a class="brew-shot__light" href="/assets/shots/packages-light.webp"><img src="/assets/shots/packages-light.webp" alt="Console package inventory showing example version spread across a fleet of Macs" width="936" height="640" loading="lazy"></a>
<a class="brew-shot__dark" href="/assets/shots/packages-dark.webp"><img src="/assets/shots/packages-dark.webp" alt="Console package inventory showing example version spread across a fleet of Macs" width="936" height="640" loading="lazy"></a>
<figcaption>The BrewMDM console, shown with invented example data.</figcaption>
</figure>
</div>

## What it is

<div class="brew-flow" aria-hidden="true">
<span class="brew-flow__node"><span class="brew-ico brew-ico--laptop" aria-hidden="true"></span><span class="brew-ico brew-ico--phone" aria-hidden="true"></span><span>Your Macs, iPhones and iPads</span></span>
<span class="brew-flow__link"></span>
<span class="brew-flow__node brew-flow__node--main"><span class="brew-ico brew-ico--server" aria-hidden="true"></span><span>Control plane and console you host</span></span>
<span class="brew-flow__link"></span>
<span class="brew-flow__node"><span class="brew-ico brew-ico--stack" aria-hidden="true"></span><span>Your Postgres database</span></span>
</div>

<div class="brew-cards brew-cards--four" markdown>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--server" aria-hidden="true"></span>

**A control plane you host.** A server and a web console, deployed as a container against a
Postgres database, on infrastructure you already run.

</div>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--laptop" aria-hidden="true"></span>

**Apple device management for every device.** Macs, iPhones and iPads use the management client built into
the operating system, so there is nothing extra to install.

</div>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--package" aria-hidden="true"></span>

**An agent for Homebrew on Macs.** A signed daemon that reports what Homebrew has installed and applies the
changes the control plane asks for, built for Apple Silicon.

</div>
<div class="brew-card" markdown>

<span class="brew-ico brew-ico--code" aria-hidden="true"></span>

**A versioned protocol between the agent and the server.** The message contract is published as JSON
Schema and both sides are generated from it, so an agent and a server can be upgraded independently
without guessing at what the other understands.

</div>
</div>

## What it is not

<div class="brew-callout" markdown>

<span class="brew-ico brew-ico--cloudoff" aria-hidden="true"></span>

It is not a hosted service, and there is no account to create here. It sends no telemetry to M7KNI,
and nothing about your fleet reaches us. The one request the control plane sends us is a certificate
signing request, when it sets up an Apple push certificate through our signing service. That request
carries no fleet data.

</div>

## Self-host release status

BrewMDM is pre-release. There is no public self-host download yet.

## Follow the project

The [features page](/features/) describes what BrewMDM does today and what is not ready yet. The
[status page](/status/) shows whether our public services answer. The
[documentation](https://docs.brewmdm.app/) covers setup, enrolment and day-to-day use as the product
stands today. The source is public. A server image is published for evaluation only, and there is no
packaged server installer yet.

## Who makes it

BrewMDM is made by **M7KNI Ltd**, a company registered in England and Wales, company number
**17385187**, at Unit 13 Freeland Park, Wareham Road, Lytchett Matravers, Poole, England, BH16 6FA.

Questions, including from journalists and from people evaluating it for a team, go to
[hello@brewmdm.app](mailto:hello@brewmdm.app). More ways to reach us are on the
[contact page](/contact/), and what we do with anything you send is on the
[privacy page](/privacy/).
