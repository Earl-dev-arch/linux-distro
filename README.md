# Nova Linux

Nova Linux is a lightweight, Debian-based desktop distribution project. It
builds a bootable live ISO with the Nova Shell desktop, Openbox, a graphical
Debian installer, and support for Debian packages and Flatpak applications.

## What is included

- **Nova Shell:** a small Python/Tkinter panel and searchable application
  launcher, designed to run on top of Openbox.
- **Graphical installation:** Debian Installer's live graphical installer is
  included in the ISO boot menu.
- **App support:** install Debian packages with APT or enable Flatpak apps from
  Flathub. This does not provide Windows application compatibility.
- **Lightweight base:** Openbox and Tint2 rather than a full heavyweight
  desktop environment.

## Build the ISO locally

Build on a Debian Trixie amd64 machine. The build downloads Debian packages,
needs several gigabytes of free disk space, and requires root for live-build.

```sh
sudo apt update
sudo apt install live-build
sudo lb config
sudo lb build
```

The resulting hybrid ISO is created in the project directory. Write it to a
USB drive with a suitable imaging tool; writing an image erases the selected
drive, so check the target carefully.

To make the local website download that ISO, copy the generated image and
create its checksum:

```sh
mkdir -p site/downloads
cp ./*.iso site/downloads/nova-linux-amd64.iso
(cd site/downloads && sha256sum nova-linux-amd64.iso > SHA256SUMS)
```

Open `site/index.html` afterward. Its local links point to those files; a
`file://` preview cannot read the GitHub release metadata, so it uses the
local download paths instead.

To rebuild from scratch after changing the live-build configuration, run
`sudo lb clean --purge`, then `sudo lb config` and `sudo lb build`.

## Build and publish with GitHub Actions

The `Build Nova Linux ISO` workflow builds the ISO on a Debian Trixie runner.
Run it manually to download a 30-day build artifact, or push a version tag to
build and publish a GitHub Release:

```sh
git tag v0.1.0
git push origin v0.1.0
```

The release contains `nova-linux-amd64.iso` and `SHA256SUMS`. GitHub Releases
limits each asset to 2 GiB; the workflow stops with an explicit error if the
image exceeds that limit.

The static download website is in `site/`. Push the project to GitHub, enable
GitHub Pages with **GitHub Actions** as the deployment source, and the Pages
workflow will publish the site. Publishing a release also redeploys the site.
The site points its download buttons at the latest GitHub Release; the ISO is
kept as a release asset rather than committed to the website repository.

## Using the live system

Choose the live entry to try Nova Linux without installing it. Choose the
graphical installer entry in the boot menu to install Debian to the computer.
The installer needs an internet connection to fetch packages and firmware
that are not present on the image.

Nova Shell provides an app menu, search, clock, and session controls. The
included application set has a file manager, terminal, text editor, web
browser, and basic appearance/audio/network tools.

Flatpak is installed with the Flathub remote configured. Install applications
from a terminal, for example:

```sh
flatpak install flathub org.gnome.Calculator
```

APT and Flatpak availability depends on the configured Debian release and
application repositories. The ISO includes Debian's `non-free-firmware`
component to improve support for common wireless and graphics hardware.

## Project layout

- `auto/config` - live-build image and installer settings
- `config/package-lists/` - packages installed in the live system
- `config/includes.chroot/` - Nova Shell, desktop session, and system files
- `config/hooks/normal/` - image customizations performed during the build

## Current scope

This repository contains the reproducible source configuration for building
the distribution; it is not a prebuilt ISO. Hardware support varies, and the
graphical installer is Debian Installer rather than a Nova-branded installer.
