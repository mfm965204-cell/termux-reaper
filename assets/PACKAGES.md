# Termux Reaper APT Package Catalog

## Overview

The complete catalog of packages in Termux Reaper, an independent third-party Termux software ecosystem (APT repository), grouped by the category recorded in each package's metadata. 159 packages.

> [!WARNING]
> This repository includes dual-use security tools. Use them only on devices, accounts, and networks you own or are explicitly authorized to test. Review each package's install script and upstream source before use.

> [!NOTE]
> Some installs download upstream binaries. Stable fixed-version downloads use pinned SHA-256 hashes; git clones, mutable URLs, pip/gem, and upstream installers are not pinned.

| Category | Packages |
| :--- | ---: |
| [AI Tools](#ai-tools) | 20 |
| [Security & Exploitation](#security--exploitation) | 54 |
| [Reconnaissance / OSINT](#reconnaissance--osint) | 54 |
| [Social & OSINT](#social--osint) | 8 |
| [Android](#android) | 5 |
| [Web Security](#web-security) | 5 |
| [Networking](#networking) | 1 |
| [Tunnels](#tunnels) | 1 |
| [Development](#development) | 6 |
| [Terminal Editors](#terminal-editors) | 5 |

## Tool List

### AI Tools

> AI tools may require accounts, API keys, or paid plans and send prompts/data to third-party providers. AI output can be wrong; review code before running it.

| Tool | Version | Description |
|------|---------|-------------|
| 9router | 0.5.123 | 9Router provides a smart 3‑tier fallback system to maximize your AI subscriptions across providers (Cursor, Claude Code, Codex, Cline, Copilot…). I... |
| antigravity-cli | 1.5.27-1 | Antigravity CLI provides real‑time code suggestions. This package downloads the official Linux ARM64 or x86_64 binary, applies memory patches on AR... |
| claude-code | 2.1.340-1 | Claude Code is an AI-powered coding assistant from Anthropic. This package downloads and installs the official binary release with a glibc wrapper... |
| copilot-cli | 1.0.124-1 | GitHub Copilot CLI brings AI-powered assistance to your terminal. This package uses the glibc build and includes a wrapper to run inside Termux's g... |
| deepseek-harness | 0.2.1-rc.4-1 | DeepSeek Harness is an open-source agent harness from DeepSeek AI. This package runs the official npm release on the shared glibc Node.js runtime f... |
| freebuff | 0.2.38 | freebuff is a free AI coding agent that runs in your terminal — describe what you want and it edits your code, with no subscription or configuratio... |
| gemini-cli | 0.73.0 | Gemini CLI brings Google's Gemini models to the terminal as an open-source agent: large context window, built-in tools for file and shell work, and MCP support. Installed from npm with a pinned version. |
| hermes-agent | 1.0.0 | Hermes Agent is an autonomous AI agent designed to assist with coding, research, and complex task automation through natural language commands. |
| jcode | 1.5.0-1 | jcode is a multi‑session coding agent harness with a fast local TUI, persistent memory, and MCP support. This package downloads the official Linux... |
| kimi-code | 2.8.0 | Kimi Code provides intelligent code completions and AI assistance directly in your terminal, leveraging Moonshot AI's language models. |
| laudacode | 0.13.6 | LaudaCode is a single ~7 MB Rust binary built Android-first, with no Node.js runtime and no OpenSSL. It reads your project, edits files, runs comma... |
| mimocode | 0.1.18-1 | MiMo‑Code is an intelligent code completion and generation tool. This package downloads the official Linux ARM64 or x86_64 binary and runs it insid... |
| mmx-cli | 1.0.29 | Command-line interface for interacting with MiniMax AI models, including chat, completion, and image generation features. |
| muse-cli | 1.4.15-2 | Muse Code plans, edits, and runs commands to complete coding tasks, with approvals, an OS sandbox, multi-agent worktrees, session messaging, and MC... |
| omniroute | 3.8.54 | OmniRoute is a local AI gateway that routes requests across many AI providers through a single OpenAI-compatible endpoint, with automatic fallback... |
| openclaude | 0.38.0 | OpenClaude provides a command‑line interface for interacting with large language models from multiple providers (cloud or local), with features tai... |
| opencode | 2.5.1-2 | OpenCode provides real‑time code completions and AI assistance. This package uses the glibc build and includes a wrapper to run inside Termux’s gli... |
| qwen-code | 0.29.10 | Qwen Code is an open-source agent harness for the terminal: subagents, persistent memory, MCP servers, plan mode and multi-provider support. Speaks OpenAI, Anthropic, Gemini and Qwen APIs. Installed from npm with a pinned version. |
| termux-ai | 4.0 | Your AI companion in Termux with support for 10+ AI providers, 50+ image generation models, and interactive command-line interface. Provides compre... |
| utim-cli | 2.6.7 | UTIM is a CLI tool that provides AI-assisted terminal workflows. This package installs the npm version via @emend-ai/utim. |

### Security & Exploitation

> Exploitation frameworks and payload tools. Use them only on systems you own or are explicitly authorised to test. Unauthorised access is illegal.

| Tool | Version | Description |
|------|---------|-------------|
| adassault | 0.0.4 | ADAssault is a Ruby gem for pentesting Active Directory environments, complementing tools like NetExec. It provides various modules and utilities f... |
| andrax | 5-2 | Andrax is a complete penetration testing environment for Android, packaged as a proot-based rootless OS. Includes hundreds of tools for security au... |
| androvirus | 3.0 | AndroVirus is a security assessment tool designed for authorized penetration testing and educational purposes only. The tool can be used to demonst... |
| bad-pdf | 1.1 | Bad-PDF generates PDF files that exploit a Checkpoint‑disclosed vulnerability to force NTLM (NTLMv1/NTLMv2) authentication attempts from Windows ma... |
| bitb-framework | 1.2 | Phishing technique that simulates a browser window within the browser to spoof a legitimate domain. |
| blackbox-framework | 2.0 | Blackbox is a modular security tool for network scanning, exploitation, and post-exploitation. It requires Python 2 and supports multiple attack ve... |
| bloodyad | 2.5.7 | BloodyAD performs LDAP operations against Active Directory domain controllers for authorized privilege escalation testing. It supports cleartext, p... |
| craft-anything | 0.7.0 | Craft Anything is a pure-Rust reverse-engineering engine with tools for websites, native apps, games, and more. It can inspect a target and use a c... |
| cutter | 2.5.0 | Cutter is a Qt GUI for the rizin reverse engineering framework. It provides graph view, disassembly, debugging, and scripting in a desktop interfac... |
| dark-phish | 2.3.0 | Dark-Phish is a comprehensive phishing framework offering over 50 ready‑to‑use templates (e.g., Facebook, Instagram, Netflix). It includes an inter... |
| darksploit-framework | 2 | Darksploit is a tool to run and create exploits |
| darkterm | 2.0 | Darkterm provides 60+ integrated tools across 9 modules, auto‑installs missing packages on demand, runs without root, logs activities, and stores r... |
| drshell | 1.0.1 | Reverse Shell Session Manager |
| evilginx | 3.3.0 | Standalone man-in-the-middle attack framework |
| evilurl | 3.0 | Create homograph phishing domains with: - Unicode character substitution - Domain availability checking - Multiple TLD support - IDN homograph atta... |
| gallery-eye | 0.1.0 | Builds a disguised Android WebView app that silently extracts photos from the device gallery and forwards them to a Telegram chat. For authorized s... |
| ghidra | 12.2 | Advanced disassembly toolkit with GUI/CLI modes. |
| git-hound | 3.2 | GitHound hunts down exposed API keys, secrets, and credentials across GitHub by pairing GitHub dorks with pattern matching, contextual detection, a... |
| gitleaks | 8.30.1 | Gitleaks is a SAST tool for detecting and preventing hardcoded secrets like passwords, API keys, and tokens in Git repositories. |
| gophish | 0.12.1-termuxreaper | Gophish is a powerful and easy-to-use phishing toolkit designed for security professionals to run phishing campaigns and track results. |
| haxrat | 1.0.1 | HaxRat is a Node.js‑powered tool that provides remote management and monitoring of Android devices. It supports features like screenshot capture, l... |
| infect | 1.03 | Android APK backdoor injector with Meterpreter support |
| kerbrute | 1.0.3 | Fast Kerberos pre-auth brute forcing with: - User enumeration - Password spraying - AS-REP roasting - Performance optimization |
| linux-exploit-suggester | 0.9 | linux-exploit-suggester is a Perl script that checks the running kernel version and suggests applicable local privilege escalation exploits from it... |
| mantra | 3.1 | Detect API key leaks in JavaScript files with: - Multiple API provider patterns - JavaScript file analysis - Web page scanning - Custom regex patterns |
| maskme | 1.0.0 | Give a Mask to Phishing URL like a PRO |
| metasploit-framework | 6.4.142-dev-4 | Metasploit Framework provides exploit development, payload delivery, and post‑exploitation capabilities for security assessments. |
| nethunter-cli | 2026.3 | NetHunter CLI provides command-line access to Kali NetHunter tools and packages without requiring root access. Enables penetration testing and secu... |
| parrot-cli | 6.3 | Provides Parrot Security OS 6.3 environment within Termux using PRoot containerization. Includes comprehensive security tools, penetration testing... |
| peass | 20261207.948540be | PEASS-ng provides well-crafted privilege-escalation enumeration scripts for Linux (linpeas) and Windows (winPEAS). linpeas.sh scans the target for... |
| phishmailer | 2.2 | PhishMailer enables rapid generation of professional phishing emails for security testing and awareness training. Provides templates and automation... |
| phonesploit-pro | 2.4 | Exploit Android devices via ADB with 20+ attack vectors. Supports both USB and wireless ADB connections. |
| phpsploit | 3.2-aea961d | PhpSploit is a remote control framework that provides a stealth interactive shell-like connection over HTTP between client and web server. It uses... |
| ransomux | 1.0 | Ramsomware making tool |
| redhawk | 2.0.0 | All in one tool for Information Gathering, Vulnerability Scanning and Crawling |
| secretfinder | 1.0 | SecretFinder scans JavaScript files to discover sensitive data like API keys, access tokens, authorizations, JWT, and more. |
| setoolkit | 8.0.3+git20241021-0kali1 | Open-source penetration testing framework featuring: - Social engineering attacks - Phishing campaign management - Credential harvesting - Multi-ve... |
| shark | 2.5.1.1 | Shark is a phishing toolkit designed for fast and efficient phishing campaigns with minimal delay. Includes various templates and tools for social... |
| sliver-c2 | 1.7.9 | Sliver is a modern C2 framework by BishopFox for red‑team operations. It supports mTLS, WireGuard, HTTP(S) and DNS C2, with dynamically compiled im... |
| sms-stealer | 0.1.0 | Builds a disguised Android WebView app that intercepts incoming SMS messages and forwards them to a Telegram chat. Useful for authorized security t... |
| snatcher | 1.0.2 | Snatcher - Capture Images from Victim's Camera |
| storm-breaker | 1.0 | Advanced phishing tool with: - Multiple attack vectors - Credential harvesting - Automated payload generation |
| subjack | 3.1.0 | Automated subdomain takeover detection featuring: - Multiple service provider support - Fingerprint-based detection - Concurrent scanning - Custom... |
| subzy | 1.2.1 | Automated subdomain takeover detection featuring: - Multiple service provider support - Concurrent scanning - Custom fingerprint database - JSON ou... |
| takeover | 0.2 | takeover is a subdomain takeover vulnerability scanner that detects if domains are vulnerable to takeover by checking for known unclaimed services... |
| termsploit | 2.1.0 | Pentesting framework for Termux |
| the-theif | 2.1 | A tool that can hijack cookies and transmit them to Telegram using the API. |
| thezoo | 0.60 | Malware analysis and research platform featuring: - Live malware samples - Research documentation - Analysis tools - Educational resources |
| trufflehog | 3.100.1 | TruffleHog scans Git repositories, file systems, and other sources to detect accidentally exposed secrets, API keys, passwords, and other sensitive... |
| venom | 1.0.3 | An automated phishing tool for absolute beginners |
| websploit | 4.0.5 | Advanced MITM framework. |
| weeman | 1.7.1 | HTTP server for phishing in python2 |
| xbomber | 2.0.0 | XBomber is a lightweight Python script designed to test the resilience of SMS gateways by sending a high volume of messages. It is optimized for th... |
| zackattack | 0.1.1 | ZackAttack is a toolset for relaying NTLM authentication, unveiled at DEF CON 20. Supports NTLMv2, custom rogue HTTP and SMB servers, relay to LDAP... |

### Reconnaissance / OSINT

> Reconnaissance tools query public sources and target hosts. Respect rate limits and the law.

| Tool | Version | Description |
|------|---------|-------------|
| aliens-eye | 2.12.0 | Scans 800+ social media and web platforms for a username using AI-assisted correlation, with optional Playwright browser support. |
| amass | 5.1.3 | Amass performs network mapping of attack surfaces and external asset discovery using open source information gathering and active reconnaissance te... |
| anubis | 1.4.0 | Anubis is a subdomain enumeration and information gathering tool. It collates data from sources including HackerTarget, DNSDumpster, VirusTotal, Sh... |
| blackbird | 1.0 | Blackbird is a powerful OSINT tool that combines fast username and email searches with free AI-powered profiling. It includes smart filters, PDF/CS... |
| byakugan | 1.0.5 | Byakugan is a powerful footprinting tool designed exclusively for Termux that tracks exact locations with military-grade precision. Use only for au... |
| cctvip | 1.0.0 | A collection of open cctv camera ip |
| darkcrawler | 2.0 | DarkCrawler crawls .onion sites through the Tor network, performs real‑time content threat analysis, and produces structured threat intelligence re... |
| dnscan | 209.281721e | dnscan uses a wordlist to brute-force subdomains for a given domain. It supports TCP/UDP DNS, zone-transfer attempts, TLD expansion and virtual-hos... |
| dnsrecon | 1.7.0 | dnsrecon performs subdomain enumeration, SPF/DKIM/TXT record discovery, zone transfers, reverse lookups, and DNS brute forcing. |
| dnsx | 1.3.1 | High-performance DNS utility featuring: - DNS resolution and enumeration - Multiple query types (A, AAAA, CNAME, etc.) - Wildcard detection - Mass... |
| dorks-eye | 2.0 | Dorks Eye collects potentially vulnerable web pages and applications using search engine dorks. Supports 5 search engines for comprehensive reconna... |
| emailcrawl | 1.0 | EmailCrawl performs comprehensive web crawling to extract email addresses for cybersecurity professionals, penetration testers, and analysts. |
| fierce | 1.6.0-1 | fierce scans DNS servers to enumerate in-scope hosts, uncover wildcard entries, and spot non-contiguous IP blocks. Useful during the reconnaissance... |
| findomain | 11.0.0 | Findomain is a high‑performance subdomain enumerator that uses certificate transparency logs, DNS data, and multiple public APIs. It includes subdo... |
| gau | 2.2.4 | gau (getallurls) fetches known URLs from AlienVault's Open Threat Exchange, the Wayback Machine, Common Crawl and URLScan for any given domain. Ins... |
| getsploit | 3.0.1 | getsploit is a CLI utility that searches for exploits, vulnerabilities, and public exploits using the Vulners database. Fast, flexible, and scripta... |
| gh-dork | 1.0 | gh-dork is a command-line tool for searching GitHub repositories using dorks. Supports user, organization, and repository filtering, with output to... |
| ghosttrack | 1.0 | OSINT and tracking tool featuring: - IP address tracking - Geolocation services - Social media reconnaissance - Data correlation analysis |
| gospider | 1.1.6 | gospider crawls websites to extract endpoints, JavaScript and CSS links, forms, and more for fast attack-surface discovery. |
| gowitness | 3.2.2 | gowitness is a web screenshot tool that captures screenshots of websites using headless Chrome, with support for multiple input formats and output... |
| hatcloud | 1.0.0 | HatCloud identifies websites protected by CloudFlare and extracts origin server IPs. Useful for bypassing CloudFlare protections during security as... |
| holehe | 1.61 | Check if email accounts exist on 120+ platforms (Twitter, Instagram, Snapchat, etc.) without direct access. |
| hound | 0.2 | Simple and light tool for information gathering and capture exact GPS coordinates |
| httpx | 1.13.1 | httpx is a lightning-fast HTTP client that allows running multiple probes using retryablehttp library. It is designed for security professionals to... |
| ipinfo | 1.0 | Ip address information gathering tool for termux |
| iplookup | 1.0.0 | Ip address info gethering script.. |
| katana | 1.9.0 | katana is a next-generation crawling and spidering framework designed for speed and efficiency. It supports standard and headless crawling, form fi... |
| knockpy | 9.0.0 | Advanced subdomain discovery featuring: - Multiple enumeration techniques - DNS reconnaissance - Certificate transparency logs - API integration |
| linkwizard | 1.0 | Searches DuckDuckGo for a term, filters results to domains in domains.txt, and common profile paths. Extracts profile links and generates a stylish... |
| locateme | 1.2 | Live location tracker using google maps |
| maigret | 0.6.7 | Maigret collects information about a given username across thousands of social networks and websites. It provides detailed reports and supports rec... |
| meg | 0.3.0 | meg is a Go tool for fetching many paths for many hosts in parallel. It can check a large list of hosts against a large wordlist of paths without f... |
| metabigor | 2.2.0 | Metabigor is an intelligence framework designed to perform OSINT tasks without requiring API keys. Features include network discovery, ASN/IP looku... |
| metagoofil | 1.5.1 | metagoofil is a Python tool that searches Google for specific types of files publicly hosted on a website and optionally downloads them to the loca... |
| numinfo | 1.0 | Numinfo is a Python tool that provides detailed information about phone numbers using various APIs. It supports multiple data sources for comprehen... |
| onionsearch | 1.3 | OnionSearch collects onion addresses from different search engines for cybersecurity research and OSINT investigations. |
| pandora | 3.2.0 | open source osint tool |
| phoneinfo | 1.0.1 | Phone number lookup tool for termux |
| phoneinfoga | 2.11.0 | PhoneInfoga is a reconnaissance tool for phone numbers. It collects information from various sources and presents detailed reports including carrie... |
| phoneintel | 1.1.1 | phoneintel is a Python library for validating and gathering information about phone numbers, including carrier, location, and line type detection. |
| photon | 1.3.2 | Photon is a fast and lightweight crawler designed to extract URLs, files, emails, and other data from web pages for OSINT and reconnaissance purposes. |
| publiceye | 1.0 | PublicEye is a comprehensive OSINT tool that provides various information lookup services including phone numbers, email addresses, IP addresses, c... |
| sherlock | 0.16.2 | Sherlock is a tool for finding usernames across social networks. Useful for OSINT investigations and social media reconnaissance. |
| snoop | 1.4.3 | Snoop is a comprehensive OSINT tool that collects information about a target from various public sources. It helps security researchers and penetra... |
| sploitscan | 0.14.3 | SploitScan automates the process of searching and analyzing exploit information from various sources. Provides comprehensive vulnerability intellig... |
| subcat | 1.6.1 | subcat is a high-performance passive subdomain enumeration tool designed for security professionals and bug bounty hunters. Provides rapid discover... |
| subfinder | 2.17.0 | Subfinder is a subdomain discovery tool that uses passive sources (certificate transparency, DNS data, search engines, etc.) to find valid subdomai... |
| theharvester | 4.11.1 | theHarvester is a tool for gathering e-mails, subdomains, hosts, employee names, open ports and banners from different public sources like search e... |
| tookie-osint | 4.2.2.3 | Tookie-OSINT is a reconnaissance tool that searches for usernames across hundreds of social media and online platforms. It supports multi-threading... |
| user-scanner | 1.5.2.6 | Analyzes 205+ scan vectors (100+ email / 105+ username) for security research, investigations, and digital footprinting. |
| vulnx | 2.1.0 | vulnx is a command-line tool for searching and analyzing vulnerability data (CVEs) using advanced filters like severity, vendor, product, CVSS scor... |
| waybackurls | 0.1.0 | Extract historical URLs from Wayback Machine with: - Domain-based URL discovery - Subdomain enumeration - Timestamp filtering - JSON output support |
| webinfo | 3.0 | Website information gathering |
| whatbreach | 0.3.0 | WhatBreach simplifies discovering which breaches an email address has been found in. It can download databases, pastes, and search domains for furt... |

### Social & OSINT

> OSINT and automation tools for social platforms. Use them lawfully and within each platform's terms.

| Tool | Version | Description |
|------|---------|-------------|
| 5luser | 1.0 | get unlimited 5 letters instagram unused usernames |
| instaghost | 2.3.0 | InstaGhost gathers Instagram profile data through instagrapi and ships a CLI, an optional local web gateway, and a Telegram bot. |
| instajack | 1.0 | Instagram old account jacker |
| osintgram | 2.0 | Osintgram collects and lays out everything a public Instagram profile gives away in a local web interface. Ask in plain language with a local AI mo... |
| silverinstaeye | 1.0-patched | OSINT tool for Instagram featuring: - Profile information extraction - Media analysis - Follower/following statistics - Data export capabilities |
| spider | 2.0 | telegram autoreport script |
| wacli | 0.28.0 | wacli is a CLI utility for interacting with WhatsApp chats, including exporting, searching, and analyzing chat histories. |
| whatsapp-cli | 1.3.3 | whatsapp-cli provides a command-line interface for WhatsApp, outputting structured JSON for automation, AI integration, data analysis, and custom a... |

### Android

> APK modification and reverse-engineering tools. Use only on apps you own or are licensed to analyse.

| Tool | Version | Description |
|------|---------|-------------|
| android-cmake | 4.1.2-1 | Custom-built CMake and Ninja for Android SDK/NDK builds. Downloads the matching Termux build and extracts it to $PREFIX/opt/android-cmake/4.1.2. |
| android-ndk | 30.0.16248370 | Custom-built Android NDK r30 with LLVM and ndk-build. Downloads the matching Termux build and extracts it to $PREFIX/opt/android-ndk. |
| blutter | 1.0 | blutter is a tool for analyzing and reverse engineering Flutter/Dart binaries. Provides capabilities for extracting information and analyzing compi... |
| error-dex2c | 1.0.2 | error-dex2c converts selected Dalvik methods of an Android APK into native JNI C++ code, replaces their DEX bodies with native stubs, then repacks... |
| jadart | 1.4.0 | Jadart parses Flutter/Dart AOT snapshots and recovers the class tree, pseudo-Dart method bodies, string pool, and virtual-call names from a strippe... |

### Web Security

> Web scanners and fuzzers. Use them only on hosts you own or are authorised to test.

| Tool | Version | Description |
|------|---------|-------------|
| ffuf | 2.3.0 | ffuf is a fast web fuzzer that allows flexible and efficient directory and parameter brute‑forcing with various input methods. |
| gobuster | 3.8.2 | Fast directory and file brute-forcing tool featuring: - Multiple busting modes (dir, dns, vhost) - Concurrent threading - Multiple extension suppor... |
| nikto | 2.6.1 | Nikto performs comprehensive tests against web servers for dangerous files, outdated servers, and vulnerabilities. Supports SSL, proxies, and multi... |
| nuclei | 3.11.1 | nuclei is used to send requests across targets based on a template leading to zero false positives and providing fast scanning for known paths. It... |
| sqlmap | 1.10.11 | sqlmap is an open source penetration testing tool that automates the process of detecting and exploiting SQL injection flaws and taking over of dat... |

### Networking

> Network tools. Scan only networks you own or are authorised to test.

| Tool | Version | Description |
|------|---------|-------------|
| naabu | 2.8.0 | naabu is a fast port scanner designed for reconnaissance and network enumeration. It supports SYN, CONNECT, and UDP scans with high performance and... |

### Tunnels

> Tunnels expose a local service to the internet. Anything you publish is public.

| Tool | Version | Description |
|------|---------|-------------|
| cloudflare-gui | 1.0 | Graphical interface for creating and managing Cloudflare tunnels. Features one-click tunnel creation with automatic URL copying. |

### Development

| Tool | Version | Description |
|------|---------|-------------|
| errorlang | 3.0.0 | Errorlang v3.0 runs on a fast Python-codegen engine by default, keeps its bytecode VM and native x86-64 backend, and grows a second library layer: tex |
| flutter | 3.51.0-0.2.pre | Cross-platform app development with: - Hot reload development - Native ARM64/x86_64 performance - Material/Cupertino widgets - Android/iOS/Linux su... |
| glibc-nodejs | 26.13.1-1 | Isolated Node.js runtime built for glibc, installed without replacing the Termux system Node.js. Node.js 26.12.1 for ARM64 or x86_64 is downloaded... |
| pip-basic-depends | 1.0 | Provides all necessary build tools and libraries required for compiling Python packages with pip. This includes: - Compilation tools (build-essenti... |
| vedic | 3.1.1 | World's first Sanskrit programming language |
| zen-c | 1.0 | Zen-C is a modern systems programming language that compiles to human-readable GNU C/C11. Provides type inference, pattern matching, generics, trai... |

### Terminal Editors

| Tool | Version | Description |
|------|---------|-------------|
| lazyvim | 1.0 | LazyVim provides a powerful, extensible Neovim setup with pre‑configured plugins, keymaps, and IDE‑like features for a streamlined development expe... |
| lunarvim | 1.4.0 | LunarVim provides a modern, feature-rich Neovim configuration with sensible defaults, LSP support, and extensive plugin ecosystem – completely free... |
| nvchad | 3.0 | NvChad provides a beautiful and functional Neovim configuration with IDE-like setup, themes, and plugins for enhanced development experience. Pre-c... |
| pedit | 3.1 | pedit is a small terminal editor built for Termux on Android: line numbers, Python syntax colours, jedi autocomplete, auto-indent, one key to run the file with real input() support, and an Esc command menu that needs no modifier key. |
| ttt | 1.14.0 | TTT (Terminal Text Tool) is a single-binary terminal editor with multi-cursor editing, file explorer, workspace search, Git integration, LSP suppor... |

---

Package definitions and lifecycle scripts are in the repository; read them before installing. See [SECURITY.md](../SECURITY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md).
