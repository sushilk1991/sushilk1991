<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
  <img alt="Sushil Kumar: open-source tools for AI coding agents and local-first Mac apps, Bangalore" src="assets/header-light.svg" width="900">
</picture>

# Hi, I'm Sushil

I build open-source tools for people who work with AI coding agents, and Mac apps that run on your own machine. I'm based in Bangalore. Before this I was CTPO at Airlearn, and a cofounder at Graphy, NextLevel, and Loco.

## What I've built

- **[Velora](https://github.com/sushilk1991/velora)** ![Velora stars](https://img.shields.io/github/stars/sushilk1991/velora?style=flat-square&label=stars&color=475569): free, on-device dictation for Apple Silicon Macs. Hold a key, speak, and Velora types cleaned-up text into any app. [Website](https://sushilk1991.github.io/velora/)
- **[PhoneDock](https://github.com/sushilk1991/phonedock)** ![PhoneDock stars](https://img.shields.io/github/stars/sushilk1991/phonedock?style=flat-square&label=stars&color=475569): lets coding agents use Android emulators, iOS simulators, and real phones. It's a Mac app with an MCP server, a CLI, and SDKs. [Website](https://sushilk1991.github.io/phonedock/)
- **[yoyo](https://github.com/sushilk1991/yoyo)** ![yoyo stars](https://img.shields.io/github/stars/sushilk1991/yoyo?style=flat-square&label=stars&color=475569): a small CLI that lets coding agents call each other, so Claude can write and Codex can review. It's one Python file with no dependencies.
- **[Wisp](https://github.com/sushilk1991/wisp)** ![Wisp stars](https://img.shields.io/github/stars/sushilk1991/wisp?style=flat-square&label=stars&color=475569): interactive animation that your coding agent builds as one readable JSON file, with a CLI that checks the result. [Try it in the browser](https://sushilk1991.github.io/wisp/)
- **[Coreader](https://github.com/sushilk1991/co-reader)** ![Coreader stars](https://img.shields.io/github/stars/sushilk1991/co-reader?style=flat-square&label=stars&color=475569): a reading app for Mac. EPUB, PDF, MOBI, and articles sit on one shelf, notes stay as plain Markdown, and the AI panel runs on the agent apps you already have.
- **[know](https://github.com/sushilk1991/know-cli)** ![know stars](https://img.shields.io/github/stars/sushilk1991/know-cli?style=flat-square&label=stars&color=475569): gives AI coding agents the code they need in three tiers (map, context, deep), so they read less of what they don't.
- **[baton](https://github.com/sushilk1991/baton)** ![baton stars](https://img.shields.io/github/stars/sushilk1991/baton?style=flat-square&label=stars&color=475569): queues heavy jobs such as browser renders, video encodes, and local ML across every agent on one machine.

## How the coding-agent tools fit together

```mermaid
flowchart LR
  A["Your coding agent"] --> Y["yoyo: calls other agents to review and cross-check"]
  A --> K["know: tiered code context"]
  A --> P["PhoneDock: phones and emulators"]
  A --> B["baton: queues heavy local jobs"]
  A --> W["Wisp: animations from one JSON file"]
```

## Install on a Mac

`brew install --cask sushilk1991/tap/velora`

Get PhoneDock from its [latest release](https://github.com/sushilk1991/phonedock/releases/latest) and Coreader from its [latest release](https://github.com/sushilk1991/co-reader/releases/latest).
