#!/data/data/com.termux/files/usr/bin/bash

GREEN="\e[32m"
RED="\e[31m"
YELLOW="\e[33m"
BLUE="\e[34m"
CYAN="\e[36m"
MAGENTA="\e[35m"
RESET="\e[0m"
CHECK="✅"
CROSS="❌"
INFO=">> "
WARN="❗"

SILENT_MODE=false

while getopts "s" opt; do
  case $opt in
    s) SILENT_MODE=true ;;
    *) handle_error "Invalid option: -$OPTARG" ;;
  esac
done

print_header() {
    echo -e "\n${BLUE}========================================${RESET}"
    echo -e "$1"
    echo -e "${BLUE}========================================${RESET}"
}

handle_error() {
    echo -e "\n${RED}${CROSS} Error: $1${RESET}"
    exit 1
}

run_command() {
    local description="$1"
    local command="$2"

    if [ "$SILENT_MODE" = false ]; then
        echo -e "${YELLOW}${INFO} ${description}...${RESET}"
    fi

    if eval "$command" > /dev/null 2>&1; then
        if [ "$SILENT_MODE" = false ]; then
            echo -e "${GREEN}${CHECK} ${description} completed successfully!${RESET}"
        fi
        return 0
    else
        handle_error "Failed to ${description,,}"
        return 1
    fi
}

display_logo() {
    echo -e "${MAGENTA}"
    echo -e "  ████████╗███████╗██████╗ ███╗   ███╗██╗   ██╗██╗  ██╗"
    echo -e "  ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║   ██║╚██╗██╔╝"
    echo -e "     ██║   █████╗  ██████╔╝██╔████╔██║██║   ██║ ╚███╔╝ "
    echo -e "     ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║   ██║ ██╔██╗ "
    echo -e "     ██║   ███████╗██║  ██║██║ ╚═╝ ██║╚██████╔╝██╔╝ ██╗"
    echo -e "     ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝ ╚═════╝ ╚═╝  ╚═╝"
    echo -e "                  R E A P E R   R E P O"
    echo -e "${RESET}"
    echo -e "${CYAN}Termux Reaper Repository Installer${RESET}"
    echo -e ""
}

check_install_x11_repo() {
    if [ -f "$PREFIX/etc/apt/sources.list.d/x11.list" ]; then
        if [ "$SILENT_MODE" = false ]; then
            echo -e "${GREEN}${CHECK} X11 repository is already installed.${RESET}"
        fi
    else
        if [ "$SILENT_MODE" = false ]; then
            echo -e "${YELLOW}${INFO} X11 repository not found, installing...${RESET}"
        fi
        if apt install x11-repo -y > /dev/null 2>&1; then
            if [ "$SILENT_MODE" = false ]; then
                echo -e "${GREEN}${CHECK} X11 repository installed successfully!${RESET}"
            fi
        else
            if [ "$SILENT_MODE" = false ]; then
                echo -e "${YELLOW}${WARN} Failed to install X11 repository, but continuing...${RESET}"
            fi
        fi
    fi
}

check_glibc_repo() {
    if [ -f "$PREFIX/etc/apt/sources.list.d/glibc.list" ]; then
        if [ "$SILENT_MODE" = false ]; then
            echo -e "${GREEN}${CHECK} glibc repository is already installed.${RESET}"
        fi
    else
        if [ "$SILENT_MODE" = false ]; then
            echo -e "${YELLOW}${INFO} glibc repository not found, installing...${RESET}"
        fi
        if apt install glibc-repo -y > /dev/null 2>&1; then
            if [ "$SILENT_MODE" = false ]; then
                echo -e "${GREEN}${CHECK} glibc repository installed successfully!${RESET}"
            fi
        else
            if [ "$SILENT_MODE" = false ]; then
                echo -e "${YELLOW}${WARN} Failed to install glibc repository, but continuing...${RESET}"
            fi
        fi
    fi
}

if [ "$SILENT_MODE" = false ]; then
    clear
    display_logo
    echo -e "${INFO} This script will:"
    echo -e "  • Install X11 repository if needed"
    echo -e "  • Add the Termux Reaper repository"
    echo -e "  • Download and install the GPG key"
    echo -e "  • Configure package management"
    echo -e "  • Update your package list"
fi

check_install_x11_repo
check_glibc_repo

run_command "Creating repository directory" "mkdir -p \$PREFIX/etc/apt/sources.list.d"
run_command "Adding Termux Reaper repository" "echo 'deb [arch=all] https://mfm965204-cell.github.io/termux-reaper termuxreaper main' > \$PREFIX/etc/apt/sources.list.d/termuxreaper.list"

run_command "Downloading GPG key" "curl -sL https://github.com/mfm965204-cell/termux-reaper/raw/main/assets/termuxreaper.gpg -o \$PREFIX/etc/apt/trusted.gpg.d/termuxreaper.gpg"

run_command "Updating package repositories" "apt update -y"


install_reaper_command() {
    local dest="$PREFIX/bin/reaper"
    local src=""

    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/cli/reaper" ]; then
        src="$(dirname "${BASH_SOURCE[0]}")/cli/reaper"
    fi

    if [ -n "$src" ]; then
        cp "$src" "$dest" || return 1
    else
        curl -fsSL --max-time 30 \
            "https://raw.githubusercontent.com/mfm965204-cell/termux-reaper/main/cli/reaper" \
            -o "$dest" || return 1
    fi

    chmod +x "$dest" || return 1
    "$dest" version >/dev/null 2>&1 || return 1
    return 0
}

if [ "$SILENT_MODE" = false ]; then
    echo -e "${YELLOW}${INFO} Installing the reaper command...${RESET}"
fi
if install_reaper_command; then
    if [ "$SILENT_MODE" = false ]; then
        echo -e "${GREEN}${CHECK} reaper command installed${RESET}"
    fi
else
    echo -e "${YELLOW}${WARN} Could not install the reaper command, but the repository itself is ready.${RESET}"
fi

print_header "${GREEN}🎉 Termux Reaper Repository Setup Complete! 🎉${RESET}"
echo -e "${INFO} You can now install packages from the Termux Reaper repository."
echo -e "${INFO} Install tools with:  pkg install <tool-name>${RESET}"
echo -e "${INFO} Or with the new helper:"
echo -e "      ${CYAN}reaper info <tool-name>${RESET}     what a package is, version, size, dependencies"
echo -e "      ${CYAN}reaper install <tool-name>${RESET}  check it exists, then install it"
echo -e "      ${CYAN}reaper list${RESET}                every package in the repository"
echo -e "      ${CYAN}reaper search <text>${RESET}       search names and descriptions"
echo -e "\n${INFO} Thank you for using Termux Reaper repository!${RESET}"
