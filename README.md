![Tidy OS Professional](art/banner.png)

# Tidy OS Professional for Raspberry Pi

A ready-to-flash system for the **Raspberry Pi 4, 400, 5 and 500 / 500+**. It is Raspberry Pi OS underneath, so everything that runs on a Pi runs here, with its own start-up, look, setup and apps. Every game and app is already on the card, so you can set it up without the internet.

**[Download the image](https://github.com/hardwaremack-prog/Tidy-OS-Professional/releases/latest)**

![The desktop and menu](docs/desktop.png)

## Put it on a card

You need an SD card of **16 GB or more** (32 GB is comfortable). Everything on the card gets erased.

1. Download the `.img.xz` file. Don't unzip it.
2. Open [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Choose your Pi, then for the operating system pick **Use custom** and choose the file.
3. Pick the card. If it offers to apply settings, say **No**: Tidy Setup asks for all of that.
4. Write it, put the card in the Pi and turn it on.

## First start

Tidy Setup opens by itself:

![Tidy Setup](docs/setup.png)

1. **Where to install.** Stay on this card, or copy to an NVMe, USB 3.0 drive or another SD card.
2. **Language and time**, then **Wi-Fi** (you can skip it).
3. **Your account.** Name, password, computer name.
4. **Your Pi.** Which one you have, and speed levels 1, 2 or 3 for the CPU and graphics.
5. **Server or workstation, games, apps and settings.** Tick what you want and press **Install**.

It restarts when it's done. Your icons are in folders on the Desktop.

### Installing to another drive

Pick **Another drive** on the first page. **Everything on that drive is erased.** Tidy OS copies itself over, then you restart from that drive and Setup carries on there. The card still works afterwards, so keep it as your installer.

If the Pi keeps starting from the card, take the card out. A Pi 4 or 400 can't start from NVMe without a USB adapter.

### Staying on the same card

Pick **This card**. Tidy OS grows to fill it on the first start.

## Always included

| | |
|---|---|
| **RPi Task Manager** | Speeds, temperatures, hotspot and overclock levels |
| **The Shelf** | Your home server, at `http://localhost:8080` |
| **Tidy OLED** | The little screen, its apps and games |
| **TidyOS Pro** | The whole TidyOS Pro desktop in a window |
| **Tidy Suite** | Documents, spreadsheets and slides |
| **Installer Portal** | Add, remove and **Update All** whenever you like |

Plus what comes on a normal Pi: Chromium, LibreOffice, Thonny, the file manager, terminal and Control Centre.

## TidyOS Pro on a Pi

![TidyOS Pro in a window](docs/tidyos-pro.png)

TidyOS Pro was written for ESP32 boards. Here it isn't in a virtual machine: the same 3.6.25 source is compiled to run directly on the Pi, so it starts in seconds and uses very little processor time. Open it from the **Tidy** menu or the Apps folder.

- Its files are in the **TidyOS Pro** folder in your home folder. That folder is its "SD card".
- Sound plays through the Pi.
- The 900 MHz radio, Coms mesh, GPS and board cloning need a real board, so those say so instead.
- It answers only on the Pi itself. To open it from other computers, run `/usr/lib/tidyos/tidyos-pro --lan`. There is no password, so only do that on a network you trust.
- New versions of it come with new versions of Tidy OS, not with Update All.

## Start-up and shutdown

Both show the Tidy logo with a running list of what the Pi is starting or stopping. Press **Esc** for the plain text log.

| Starting | Shutting down |
|---|---|
| ![Start-up](docs/start-up.png) | ![Shutdown](docs/shutdown.png) |

## If something goes wrong

- **Won't start after an overclock:** put the card or drive in another computer, open `config.txt` on the small boot drive and delete the lines between `# >>> rpi500-taskmgr overclock >>>` and `# <<< rpi500-taskmgr overclock <<<`, and the same for `graphics boost`. On a Pi 4 or 400 the lines say `rpi400`.
- **An app didn't install:** open the Installer Portal from the Desktop and install it again with the internet connected. Details are in `/var/log/tidy-setup.log`.
- **Start over:** write the card again, or install to the drive again from the card.

## What has been tested

It **hasn't run on a real Pi yet**. Every build goes through these checks on GitHub's ARM machines:

| Check | How |
|---|---|
| Kernel, start-up screen, services | Started in an emulated Raspberry Pi 3 (the emulator has no Pi 4 or 5). The watchdog, graphics driver and first-boot resize had to be switched off there; plain Raspberry Pi OS needs the same |
| Tidy Setup opens by itself | The real image in a container, with a pretend screen |
| Account, region and apps | The whole setup with **no network**: 90+ apps, no failures |
| Desktop, menu, Task Manager, TidyOS Pro, Portal | Opened and photographed |
| Copying to another drive | Copied to a pretend drive and compared, but not started from it |

**Not tested:** a real Pi 4, 400, 5 or 500; starting from NVMe or USB; growing to fill the card; overclocking; Wi-Fi and Bluetooth; sound; a real OLED. PiPortal and Pironman Pilot weren't installed in the tests.

## Building it

GitHub builds the image from this repository: push to the `build` branch, or run **Build Tidy OS** under Actions. Tick *release* to publish. It starts from the newest Raspberry Pi OS Desktop (64-bit).

| Folder | What's in it |
|---|---|
| `build/` | Makes the image |
| `overlay/` | Files added to Raspberry Pi OS: Setup, theme, start-up screen |
| `tidyos-pro/` | Makes TidyOS Pro run on Linux |
| `art/`, `tools/` | The logo and what draws it |
| `tests/` | The checks every build goes through |

Built on Raspberry Pi OS and Debian. Not made by or connected with Raspberry Pi Ltd. Programs from Debian and Raspberry Pi OS keep their own licences; their source is at [debian.org](https://www.debian.org/distrib/packages) and [archive.raspberrypi.com](https://archive.raspberrypi.com/debian/).
