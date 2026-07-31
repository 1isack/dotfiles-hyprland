#!/bin/bash
# install.sh -- backs up your dotfiles into ~/dotfiles using plain copies
# (no symlinks -- the live files in ~/.config stay real files).
#
# Usage:
#   ./install.sh backup    -> copy live configs into ~/dotfiles (for git)
#   ./install.sh restore   -> (on a NEW machine) copy from ~/dotfiles into place
#   ./install.sh packages  -> print pacman/AUR install commands
#
# Since everything is a plain cp, running "backup" again after editing a live
# config will overwrite the repo copy with the newer version -- that's the
# normal workflow: edit live, then re-run backup, then git commit.

set -euo pipefail

DOTFILES="$HOME/dotfiles"

# path pairs: "source-in-repo:destination-in-home"
PATHS=(
    "config/mango:.config/mango"
    "config/niri:.config/niri"
    "config/hypr:.config/hypr"
    "config/waybar:.config/waybar"
    "config/quickshell:.config/quickshell"
    "config/kitty:.config/kitty"
    "config/foot:.config/foot"
    "config/wlogout:.config/wlogout"
    "config/cava:.config/cava"
    "config/nvim:.config/nvim"
    "config/wal:.config/wal"
    "config/spicetify:.config/spicetify"
    "config/starship.toml:.config/starship.toml"
    "local/bin:.local/bin"
    "zshrc:.zshrc"
)

do_backup() {
    mkdir -p "$DOTFILES"
    echo "==> Copying live configs into $DOTFILES"
    for pair in "${PATHS[@]}"; do
        src="${pair%%:*}"
        dst="${pair##*:}"
        live="$HOME/$dst"
        repo="$DOTFILES/$src"

        if [ ! -e "$live" ]; then
            echo "  [skip] $dst does not exist on this machine"
            continue
        fi

        mkdir -p "$(dirname "$repo")"
        rm -rf "$repo"
        cp -r "$live" "$repo"
        echo "  [copied] $dst -> $repo"
    done
    echo "==> Done. cd ~/dotfiles && git add -A && git commit -m 'update rice'"
}

do_restore() {
    if [ ! -d "$DOTFILES" ]; then
        echo "No $DOTFILES found -- clone your repo there first."
        exit 1
    fi
    echo "==> Copying from $DOTFILES into place"
    for pair in "${PATHS[@]}"; do
        src="${pair%%:*}"
        dst="${pair##*:}"
        repo="$DOTFILES/$src"
        live="$HOME/$dst"

        [ -e "$repo" ] || continue
        mkdir -p "$(dirname "$live")"
        cp -r "$repo" "$live"
        echo "  [copied] $src -> $dst"
    done
    chmod +x "$HOME/.local/bin/"*.sh 2>/dev/null || true
    echo "==> Done."
}

do_packages() {
    cat << 'PKGS'
############################################################
# Compositors -- pick what you use, don't need all three
############################################################
sudo pacman -S --needed niri hyprland
yay -S --needed mango
# xwayland-satellite: only needed for niri (X11 apps like Brave)
yay -S --needed xwayland-satellite

############################################################
# Bar / shell
############################################################
sudo pacman -S --needed waybar jq brightnessctl
yay -S --needed quickshell-git

############################################################
# Terminals
############################################################
sudo pacman -S --needed kitty foot

############################################################
# Notifications
############################################################
# Handled by the Quickshell notifications shell -- do NOT also run mako,
# they'll fight over the org.freedesktop.Notifications DBus name.

############################################################
# Wallpaper / theming pipeline
############################################################
sudo pacman -S --needed python-pywal imagemagick
yay -S --needed awww

############################################################
# Lock screen / session
############################################################
sudo pacman -S --needed hyprlock wlogout

############################################################
# Audio
############################################################
sudo pacman -S --needed pipewire pipewire-pulse wireplumber playerctl cava

############################################################
# Music player: kew -- build from source, the pacman/AUR binary
# package ships WITHOUT dbus/notification support
############################################################
sudo pacman -S --needed pkg-config faad2 taglib fftw git gcc make \
    chafa glib2 opus opusfile libvorbis libogg dbus
git clone https://codeberg.org/ravachol/kew.git
cd kew && make USE_DBUS=1 && sudo make install && cd ..

# lyrics-sync.py dependency
pip install --break-system-packages syncedlyrics

############################################################
# Screenshots / screen recording
############################################################
sudo pacman -S --needed grim slurp wl-clipboard libva-nvidia-driver
yay -S --needed gpu-screen-recorder

# NVIDIA legacy driver -- ONLY if you have a Pascal-era GPU (900/1000
# series, e.g. GTX 1050 Ti) since driver 590+ dropped support for it.
# Needs matching kernel headers and multilib enabled for the lib32 pkg.
yay -S --needed nvidia-580xx-dkms nvidia-580xx-utils lib32-nvidia-580xx-utils

############################################################
# Neovim (plugins auto-install via lazy.nvim on first launch)
############################################################
sudo pacman -S --needed neovim

############################################################
# Cursor + icon theme
############################################################
yay -S --needed bibata-cursor-theme-bin
sudo pacman -S --needed papirus-icon-theme
# alternatives (pick one instead of papirus if you want):
#   yay -S tela-icon-theme-git
#   yay -S qogir-icon-theme
#   yay -S zafiro-icon-theme-git
#   yay -S colloid-icon-theme-git

############################################################
# Image viewer + device integration (Nautilus)
############################################################
sudo pacman -S --needed swayimg gvfs gvfs-mtp mtpfs
sudo pacman -S --needed usbmuxd libimobiledevice gvfs-afc

############################################################
# Spotify theming
############################################################
yay -S --needed spotify spicetify-cli
# then: spicetify backup apply   (only if you've never run it before)

############################################################
# Shell / prompt
############################################################
sudo pacman -S --needed zsh starship

############################################################
# Terminal clock/calendar
############################################################
sudo pacman -S --needed tty-clock
# cal/ncal already ships with util-linux, nothing to install

############################################################
# Bluetooth (optional -- only if you want it back in the bar)
############################################################
sudo pacman -S --needed bluez bluez-utils
PKGS
}

case "${1:-}" in
    backup)   do_backup ;;
    restore)  do_restore ;;
    packages) do_packages ;;
    *)
        echo "Usage: $0 {backup|restore|packages}"
        exit 1
        ;;
esac
