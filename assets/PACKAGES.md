# Termux Reaper APT Package Catalog

## Overview

The complete catalog of packages in Termux Reaper, an independent third-party Termux software ecosystem (APT repository), grouped by the category recorded in each package's metadata. 22 packages.

> [!WARNING]
> This repository includes dual-use security tools. Use them only on devices, accounts, and networks you own or are explicitly authorized to test. Review each package's install script and upstream source before use.

> [!NOTE]
> Some installs download upstream binaries. Stable fixed-version downloads use pinned SHA-256 hashes; git clones, mutable URLs, pip/gem, and upstream installers are not pinned.

## Tool List

### AI Tools

> AI tools may require accounts, API keys, or paid plans and send prompts/data to third-party providers. AI output can be wrong; review code before running it.

| Tool | Version | Description |
|------|---------|-------------|
| antigravity-cli | 1.5.27-1 | Antigravity CLI provides real‑time code suggestions. This package downloads the official Linux ARM64 or x86_64 binary, applies memory patches on ARM64, and r... |

### Android

> APK modification and reverse-engineering tools. Use only on apps you own or are licensed to analyse.

| Tool | Version | Description |
|------|---------|-------------|
| android-cmake | 4.1.2-1 | Custom-built CMake and Ninja for Android SDK/NDK builds. Downloads the matching Termux build and extracts it to $PREFIX/opt/android-cmake/4.1.2. |
| android-ndk | 30.0.16248370 | Custom-built Android NDK r30 with LLVM and ndk-build. Downloads the matching Termux build and extracts it to $PREFIX/opt/android-ndk. |
| blutter | 1.0 | blutter is a tool for analyzing and reverse engineering Flutter/Dart binaries. Provides capabilities for extracting information and analyzing compiled Flutte... |
| error-dex2c | 1.0.2 | error-dex2c converts selected Dalvik methods of an Android APK into native JNI C++ code, replaces their DEX bodies with native stubs, then repacks and signs... |
| jadart | 1.4.0 | Jadart parses Flutter/Dart AOT snapshots and recovers the class tree, pseudo-Dart method bodies, string pool, and virtual-call names from a stripped libapp.so. |

### Web Security

> Security scanners and fuzzers. Use them only on hosts and networks you own or are explicitly authorised to test.

| Tool | Version | Description |
|------|---------|-------------|
| ffuf | 2.3.0 | ffuf is a fast web fuzzer that allows flexible and efficient directory and parameter brute‑forcing with various input methods. |
| gobuster | 3.8.2 | Fast directory and file brute-forcing tool featuring: - Multiple busting modes (dir, dns, vhost) - Concurrent threading - Multiple extension support - Output... |
| nikto | 2.6.1 | Nikto performs comprehensive tests against web servers for dangerous files, outdated servers, and vulnerabilities. Supports SSL, proxies, and multiple IDS ev... |
| nuclei | 3.11.1 | nuclei is used to send requests across targets based on a template leading to zero false positives and providing fast scanning for known paths. It is built w... |
| sqlmap | 1.10.11 | sqlmap is an open source penetration testing tool that automates the process of detecting and exploiting SQL injection flaws and taking over of database serv... |

### Reconnaissance

> Reconnaissance tools query public sources and target hosts. Respect rate limits and the law.

| Tool | Version | Description |
|------|---------|-------------|
| dnsx | 1.3.1 | High-performance DNS utility featuring: - DNS resolution and enumeration - Multiple query types (A, AAAA, CNAME, etc.) - Wildcard detection - Mass DNS lookups |
| gau | 2.2.4 | gau (getallurls) fetches known URLs from AlienVault's Open Threat Exchange, the Wayback Machine, Common Crawl and URLScan for any given domain. Inspired by T... |
| gowitness | 3.2.2 | gowitness is a web screenshot tool that captures screenshots of websites using headless Chrome, with support for multiple input formats and output options. |
| httpx | 1.13.1 | httpx is a lightning-fast HTTP client that allows running multiple probes using retryablehttp library. It is designed for security professionals to efficient... |
| katana | 1.9.0 | katana is a next-generation crawling and spidering framework designed for speed and efficiency. It supports standard and headless crawling, form filling, and... |
| sherlock | 0.16.2 | Sherlock is a tool for finding usernames across social networks. Useful for OSINT investigations and social media reconnaissance. |
| subfinder | 2.17.0 | Subfinder is a subdomain discovery tool that uses passive sources (certificate transparency, DNS data, search engines, etc.) to find valid subdomains for a t... |

### Networking

> Port scanning tools. Scan only networks you own or are authorised to test.

| Tool | Version | Description |
|------|---------|-------------|
| naabu | 2.8.0 | naabu is a fast port scanner designed for reconnaissance and network enumeration. It supports SYN, CONNECT, and UDP scans with high performance and low resou... |

### Secrets & Code Security

> Secret scanners read files and repositories you point them at. Keep findings private.

| Tool | Version | Description |
|------|---------|-------------|
| trufflehog | 3.100.1 | TruffleHog scans Git repositories, file systems, and other sources to detect accidentally exposed secrets, API keys, passwords, and other sensitive data usin... |

### Social & OSINT

> OSINT tools query public profiles. Use them lawfully and respect each platform's terms.

| Tool | Version | Description |
|------|---------|-------------|
| 5luser | 1.0 | get unlimited 5 letters instagram unused usernames |

### Tunnels

> Tunnels expose a local service to the internet. Anything you publish is public.

| Tool | Version | Description |
|------|---------|-------------|
| cloudflare-gui | 1.0 | Graphical interface for creating and managing Cloudflare tunnels. Features one-click tunnel creation with automatic URL copying. |

---

Package definitions and lifecycle scripts are in the repository; read them before installing. See [SECURITY.md](../SECURITY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md).
