# Security Policy

## Scope

This policy covers Termux Reaper APT packaging and install scripts. Report vulnerabilities in upstream tools to their maintainers.

## Before Installing

Package definitions and lifecycle scripts are public: read the script before installing. Some packages compile on device; others download prebuilt upstream binaries. Stable fixed-version downloads use pinned SHA-256 hashes, but git clones, mutable URLs, `pip`/`gem` installs, and upstream installers are not hash-pinned. A checksum verifies download integrity, not package safety.

APT repository metadata is GPG-signed (`InRelease`); `install.sh` installs the Termux Reaper key under `$PREFIX/etc/apt/trusted.gpg.d/`.

Some packages are dual-use security tools. Use them only on devices, accounts, and networks you own or are explicitly authorized to test.

## Report a Security Issue

Report sensitive issues through [GitHub Issues](https://github.com/mfm965204-cell/termux-reaper/issues) or the repository's private security advisory page. No response time is guaranteed.

## Legal

These tools are for educational, research, and authorized security testing only. You are responsible for complying with applicable laws, platform terms, and authorization requirements. The maintainer accepts no liability for misuse, damage, or data loss.
