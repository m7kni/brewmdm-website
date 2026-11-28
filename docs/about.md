---
title: About BrewMDM — who makes it and why
description: BrewMDM is a self-hosted control plane for Homebrew across a fleet of Macs, made by M7KNI Ltd in Poole, England.
hide:
  - navigation
  - toc
brew_chrome: true
---

# About BrewMDM

BrewMDM is a control plane for the Homebrew installs across a fleet of Macs. You run it on your own
infrastructure, an agent runs on each managed Mac, and between them they answer two questions that
get harder with every machine you add: what is actually installed out there, and when does it move.

## Why it exists

Homebrew is how most Mac software gets installed by the people who build software on Macs, and it
has no fleet story at all. Every machine upgrades whatever is newest, whenever somebody happens to
run `brew upgrade`. That is exactly right for one laptop and unworkable for a hundred: two engineers
on the same team end up on different versions of the same toolchain, a build breaks on one machine
and not another, and nobody can say what is installed across the estate without asking each person
individually.

The existing answers are device-management suites that treat Homebrew as an afterthought, or a pile
of scripts that nobody owns. BrewMDM is a self-hosted device management product for teams running
Homebrew on Macs. The control plane also manages Apple configuration profiles, declarations, software
updates and selected iPhone and iPad workflows. Some features still need production credentials or
release qualification. BrewMDM is pre-release and the standalone bundle is not yet available for
public installation.

## What it is

- **A control plane you host.** A server and a web console, deployed as a container against a
  Postgres database, on infrastructure you already run.
- **An agent on each Mac.** A signed daemon that reports what Homebrew has installed and applies the
  changes the control plane asks for, built for Apple Silicon.
- **A versioned protocol between them.** The message contract is published as JSON Schema and both
  sides are generated from it, so an agent and a server can be upgraded independently without
  guessing at what the other understands.

## What it is not

It is not a hosted service, and there is no account to create here. It has no telemetry, and
nothing about your fleet reaches us. The one request the control plane sends us is a certificate
signing request, when it sets up an Apple push certificate through our signing service. That request
carries no fleet data.

## Self-host release status

BrewMDM is pre-release. There is no public self-host download yet.

## Follow the project

The [features page](/features/) describes what BrewMDM does today and what is not ready yet. The
[status page](/status/) shows what is publicly monitored. A public administration guide is planned
and is not published yet. BrewMDM will be open source and self-hostable when it ships. If you want to
know the day that happens, the form on the [home page](/) sends exactly one email and nothing else.

## Who makes it

BrewMDM is made by **M7KNI Ltd**, a company registered in England and Wales, company number
**17385187**, at Unit 13 Freeland Park, Wareham Road, Lytchett Matravers, Poole, England, BH16 6FA.

Questions, including from journalists and from people evaluating it for a team, go to
[hello@brewmdm.app](mailto:hello@brewmdm.app). More ways to reach us are on the
[contact page](/contact/), and what we do with anything you send is on the
[privacy page](/privacy/).
