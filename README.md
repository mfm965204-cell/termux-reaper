<div align="center">
  <a href="https://github.com/mfm965204-cell/termux-reaper">
    <img alt="Termux Reaper" height="170" src="img/termuxreaper_logo.png">
    <h1>Termux Reaper APT Repository</h1>
  </a>
  <p><b>An independent third-party Termux software repository for Android, AI, and reverse-engineering tools</b></p>

  <div>
    <a href="https://github.com/mfm965204-cell/termux-reaper/stargazers">
      <img src="https://img.shields.io/github/stars/mfm965204-cell/termux-reaper?style=for-the-badge&logo=github&color=ffd700&labelColor=0d1117" alt="GitHub Stars">
    </a>
    <a href="https://github.com/mfm965204-cell/termux-reaper/blob/main/LICENSE">
      <img src="https://img.shields.io/badge/License-BSD_3--Clause-blue?style=for-the-badge&logo=opensourceinitiative&logoColor=white" alt="License">
    </a>
    <a href="https://github.com/mfm965204-cell/termux-reaper/issues">
      <img src="https://img.shields.io/github/issues/mfm965204-cell/termux-reaper?style=for-the-badge&logo=github&color=orange&labelColor=0d1117" alt="GitHub Issues">
    </a>
  </div>
</div>

**Termux Reaper** is an independent third-party Termux software repository. It packages tools that are missing from, or deliberately excluded by, the official Termux repositories.

- **One command to set up** — add the repository, key, and package manager in a single step.
- **Native Termux packaging** — tools are exposed through `$PREFIX/bin`; no root required unless a tool explicitly asks for it.
- **Signed metadata** — repository index files are GPG-signed; the installer adds the Termux Reaper key.

> [!IMPORTANT]
> This is a community project, not an official Termux repository. Packages are maintained on a best-effort basis. Review what a package does before installing it.
>
> Do not report Termux Reaper package issues to the official Termux project. They do not maintain this repository, so the report will not reach the right maintainers and only wastes everyone's time. Use [GitHub Issues](https://github.com/mfm965204-cell/termux-reaper/issues) instead.

## Contents

- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Usage](#usage)
- [Package catalog](#package-catalog)
- [How packages work](#how-packages-work)
- [Security](#security)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Support](#support)
- [License](#license)

## Requirements

- **Termux** installed from [F-Droid](https://f-droid.org/packages/com.termux/) or [GitHub releases](https://github.com/termux/termux-app/releases). The Play Store build is not supported.
- **Android 7.0 or newer**.
- A working network connection.
- Free storage. Some tools compile on device or download large upstream bundles, so installation size varies by package.

## Quick start

### 1. Add the repository

```bash
curl -fsSL https://github.com/mfm965204-cell/termux-reaper/raw/main/install.sh | bash
```

The installer adds the signed APT source and GPG key, refreshes the package lists, enables the X11 and glibc repositories used by some tools.

> [!WARNING]
> Piping a remote script to `bash` executes it immediately. If you want to inspect it first, review [`install.sh`](https://github.com/mfm965204-cell/termux-reaper/blob/main/install.sh) before running it.

### 2. Install a tool

```bash
pkg update
pkg install blutter
```

Replace `blutter` with any package from the [catalog](assets/PACKAGES.md) (`blutter`, `antigravity-cli`).

### 3. Keep packages up to date

```bash
pkg update && pkg upgrade
```

## Usage

| Task | Command |
| :--- | :--- |
| Refresh package lists | `pkg update` |
| Upgrade installed packages | `pkg upgrade` |
| Search the catalog | `pkg search <term>` |
| Install a tool | `pkg install <tool-name>` |
| Remove a tool | `pkg uninstall <tool-name>` |

### The `reaper` command

The setup script installs a small helper next to `pkg`. It reads the same
repository index, so it always agrees with what `pkg` would do.

| Command | Does |
| :--- | :--- |
| `reaper info <package>` | Version, installed size, section, dependencies, homepage, and which source it comes from |
| `reaper install <package>` | Checks the package exists, then hands it to `pkg install` |
| `reaper search <text>` | Searches package names and descriptions in this repository |
| `reaper list` | Every package in the repository, with version and section |
| `reaper update` | Refreshes the package index and the cached catalog |
| `reaper version` | Prints the helper's build stamp |

```bash
reaper info pedit
reaper install pedit
reaper search osint
```

`reaper install` never adds a package to the repository. When a name is not in
your apt index it refreshes the index once, and if that refresh fails — a
third-party mirror out of sync, for example — it downloads the published `.deb`
from this repository and installs that file directly, so one command still
works.

Already installed the repository before this helper existed? Run the setup
script once more, or fetch it directly:

```bash
curl -fsSL https://raw.githubusercontent.com/mfm965204-cell/termux-reaper/main/cli/reaper -o $PREFIX/bin/reaper
chmod +x $PREFIX/bin/reaper
```

### Remove the repository

```bash
curl -fsSL https://github.com/mfm965204-cell/termux-reaper/raw/main/uninstall.sh | bash
```

This removes the Termux Reaper APT source and signing key. Packages you have already installed are left untouched.

## Package catalog

<div align="center">
  <a href="assets/PACKAGES.md">
    <img src="https://img.shields.io/badge/Browse_Catalog-2ea44f?style=for-the-badge" alt="Browse Catalog">
  </a>
</div>

The full, always-current list is in [`assets/PACKAGES.md`](assets/PACKAGES.md).

### Packages

**159 packages** across 10 categories. The full list with versions and descriptions is in [`assets/PACKAGES.md`](assets/PACKAGES.md).

| Category | Count | Examples |
| :--- | ---: | :--- |
| **AI Tools** | 20 | `9router`, `antigravity-cli`, `claude-code`, `copilot-cli` +16 more |
| **Security & Exploitation** | 54 | `adassault`, `andrax`, `androvirus`, `bad-pdf` +50 more |
| **Reconnaissance / OSINT** | 54 | `aliens-eye`, `amass`, `anubis`, `blackbird` +50 more |
| **Social & OSINT** | 8 | `5luser`, `instaghost`, `instajack`, `osintgram` +4 more |
| **Android** | 5 | `android-cmake`, `android-ndk`, `blutter`, `error-dex2c` +1 more |
| **Web Security** | 5 | `ffuf`, `gobuster`, `nikto`, `nuclei` +1 more |
| **Networking** | 1 | `naabu` |
| **Tunnels** | 1 | `cloudflare-gui` |
| **Development** | 6 | `errorlang`, `flutter`, `glibc-nodejs`, `vedic` +2 more |
| **Terminal Editors** | 5 | `lazyvim`, `lunarvim`, `nvchad`, `pedit`, `ttt` |

AI tools may require accounts or API keys, may send data to third-party providers, and can produce incorrect output. Review generated code before running it.

## How packages work

Each entry in `packages/` is a lightweight package definition. During installation, its `postinst` script either downloads a pinned upstream release or builds the tool from source, then exposes the executable through `$PREFIX/bin`.

This approach keeps the repository small and avoids shipping stale binaries, but it means:

- Installation can take time, especially for tools that compile on device.
- Disk usage varies widely, from a few megabytes to several hundred.
- The package script is the source of truth for what gets downloaded or built.

Read the relevant [`DEBIAN/postinst`](packages/) before installing a package you do not trust. Fixed-version downloads use pinned SHA-256 checksums where upstream provides stable artifacts.

## Security

This is an independent, third-party project, not affiliated with or endorsed by the Termux project. Package scripts run with your permissions, so read the script before installing. Some packages compile on device; others download prebuilt upstream binaries. Stable fixed-version downloads use pinned SHA-256 hashes, but git clones, mutable URLs, `pip`/`gem` installs, and upstream installers are not hash-pinned. A checksum reduces download-tampering risk, not the risk of a malicious package.

APT repository metadata is GPG-signed (`InRelease`), and `install.sh` installs the Termux Reaper key. Package contents themselves are not individually signed.

Some packages are dual-use security tools. Use them only on devices, accounts, and networks you own or are explicitly authorized to test. See [SECURITY.md](SECURITY.md) for the disclosure policy.

## FAQ

- **Is this repository safe?** No package is guaranteed safe. Read the package script and upstream source, and test unfamiliar tools in isolation.
- **Is it legal to use these tools?** Only for authorized security research and testing. Unauthorized access or interception is illegal.
- **How often are packages updated?** As upstream releases are verified and issues are handled; there is no fixed schedule. Security-relevant fixes are prioritized.
- **Can I request a new tool?** Yes. Open an issue on [GitHub](https://github.com/mfm965204-cell/termux-reaper/issues).
- **Does this replace the official Termux repositories?** No. It is an additional source for tools that are not available upstream.
- **Does it work on the Play Store version of Termux?** No. Install Termux from F-Droid or GitHub.

## Troubleshooting

- **`pkg install` cannot find a package.** Run `pkg update` first, then confirm the exact package name in the [catalog](assets/PACKAGES.md).
- **A build or download fails.** Update Termux (`pkg upgrade`), free some storage, and retry. If it still fails, open an issue with the package name and the full error output.
- **`command not found` after installation.** Open a new Termux session. Most tools are symlinked into `$PREFIX/bin`, which is on `PATH` by default.
- **GPG or `InRelease` errors.** Re-run the install command to refresh the key and source entry.
- **A GUI tool does not start.** Some packages need Termux:X11 or additional runtime dependencies; check the package description and install the suggested packages.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

- **Tool requests and bug reports:** [GitHub Issues](https://github.com/mfm965204-cell/termux-reaper/issues).
- **Security reports:** follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Support

- GitHub: [mfm965204-cell/termux-reaper](https://github.com/mfm965204-cell/termux-reaper)
- Issues: [github.com/mfm965204-cell/termux-reaper/issues](https://github.com/mfm965204-cell/termux-reaper/issues)

## License

Released under the [BSD 3-Clause License](LICENSE). Termux Reaper is not affiliated with the Termux project or its maintainers.

<div align="center">
  <sub>Developed by <b>Error</b>. Review package scripts before installing.</sub>
</div>
