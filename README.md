![Tidy OS Professional](art/banner.png)

# Tidy OS Professional for Raspberry Pi

A ready-to-flash system for the **Raspberry Pi 4, 400, 5 and 500 / 500+**. It is Raspberry Pi OS underneath, so everything that runs on a Pi runs here, with its own start-up, look, setup and apps. Every game and app is already on the card, so you can set it up without the internet.

**[Install it](https://hardwaremack-prog.github.io/Tidy-OS-Professional/)** (opens Raspberry Pi Imager and always writes the newest version) or **[download the image](https://github.com/hardwaremack-prog/Tidy-OS-Professional/releases/latest)**

### 📱 [Show the devices on my network](https://hardwaremack-prog.github.io/Tidy-OS-Professional/finder/)

![The desktop and menu](docs/desktop.png)

## Put it on a card

You need an SD card of **16 GB or more** (32 GB is comfortable). Everything on the card gets erased.

**The quick way.** Get [Raspberry Pi Imager](https://www.raspberrypi.com/software/) 2.0.3 or newer, open the [install page](https://hardwaremack-prog.github.io/Tidy-OS-Professional/) and press the yellow button. Choose **Switch** when Imager asks about the list, then pick your Pi and your card. Imager downloads the newest version straight onto the card.

**With a downloaded image.** Get the `.img.xz` file from Releases and don't unzip it. In Imager pick your Pi, then **Use custom**, then the file. If it offers to apply settings, say **No**: Tidy Setup asks for all of that.

Put the card in the Pi and turn it on.

## First start

Tidy Setup opens by itself:

![Tidy Setup](docs/setup.png)

1. **Where to install.** Stay on this card, or copy to an NVMe, USB 3.0 drive or another SD card.
2. **Language and time**, then **Wi-Fi** (you can skip it).
3. **Your account.** Name, password, computer name.
4. **Your Pi.** Which one you have, and speed levels 1, 2 or 3 for the CPU and graphics.
5. **Server or workstation, games, apps and settings.** Tick what you want and press **Install**.

It restarts when it's done. Your icons are in folders on the Desktop.

### No mouse, or no keyboard

- **No mouse:** press **Ctrl+Alt+B**, put a Bluetooth mouse in pairing mode, choose it with the arrow keys and press Enter. The same keys work later on the desktop.
- **No keyboard:** the Pi notices and shows two codes. Point your phone's camera at the first to join the Pi's own temporary Wi-Fi, and Setup opens on the phone. If it doesn't, scan the second. Do everything there, including your home Wi-Fi and pairing a Bluetooth mouse or keyboard. The Pi restarts by itself when it's done.
- **A Bluetooth keyboard and nothing else:** put it in pairing mode next to the Pi and it connects by itself. If a code appears on the screen, type it on the new keyboard and press Enter.

The temporary Wi-Fi has a new password every time, works only during Setup and needs the code from your screen.

![Setting up from a phone](site/shots/phone.jpg)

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

## See your devices on your phone

**[Open Tidy Finder](https://hardwaremack-prog.github.io/Tidy-OS-Professional/finder/)** on your phone, on your home Wi-Fi, and press **Show my devices**. It lists every The Shelf, TidyOS, TidyOS Pro and Tidy OS Professional with a link to open each one, then everything else that's connected.

<img src="docs/finder.jpg" width="280" alt="Tidy Finder on a phone, with made-up devices">

A phone's browser isn't allowed to look around a network, so one Pi does it. Cards made after version 1.2.2 have it already. On a Pi you already have, run this once:

```
curl -fsSL https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main/finder/install.sh | sudo bash
```

- Put it on each Tidy OS Professional Pi if you like. That way the finder knows each one for certain instead of saying "Likely".
- It only reads pages, changes nothing, and looks only while someone has the list open. There is no password, so anyone on your Wi-Fi can open it.
- It sees the network the Pi is on. Guest Wi-Fi and some mesh routers keep devices apart.
- To take it off, run the same line ending in `sudo bash -s remove`.

## OpenArena

OpenArena is about 420 MB, which made the card too big for GitHub, so it isn't on it. Once the Pi is on the internet, open the **Games** folder on the desktop and click **Install OpenArena**. It asks for your password, downloads the game, and puts the real OpenArena icon there instead. It's also in the menu under Games, and in the Installer Portal.

## The dashboard

![The three dashboards, with made-up numbers](docs/dashboard.jpg)

The right side of the desktop shows a dashboard, like on the ESP32 boards. Pick one from the drop-down at its top, or press **⇄** for the next one. It remembers your choice.

| | |
|---|---|
| **TidyOS** | Clock, music buttons, weather with a 4-day graph, world times, daily affirmation, news, stocks, System Info and the day-and-night map |
| **TidyOS Pro** | Clock, weather, wind, humidity, storms, tropo ducting, sun and HF bands, Kp, weather alerts, stocks, news and the map |
| **Computer Professional** | Processor and each core, temperature, memory, storage, network speed and ping, busiest programs, and what's running (click The Shelf, Tidy Finder or TidyOS Pro to open it) |

- It stays under your windows. To bring it in front, open **Tidy Dashboard** from the **Tidy** menu; do it again to put it back.
- **✕** closes it for good. Opening it from the menu brings it back.
- **Drop files** on it and they're copied to the **Incoming** folder in your home folder.
- **Music** plays the songs and MIDI files in your **Music** folder, shuffled. **N** is the next song.
- Click **NEWS** or **STOCKS** to turn which way they move. Point at the temperature graph to read it.
- Weather needs your rough location, so it's looked up from your internet address, the same way the boards do it. Computer Professional only sends a ping to check the internet.
- The Pro one can't show 900 MHz readings, because the Pi has no such radio. It says whether a USB radio board is plugged in.

Cards made after version 1.2.3 have it already. On a Pi you already have, run this once:

```
curl -fsSL https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main/dashboard/install.sh | sudo bash
```

Run it again to update. To take it off, end the line with `sudo bash -s remove`.

## TidyOS Pro on a Pi

![TidyOS Pro in a window](docs/tidyos-pro.png)

TidyOS Pro was written for ESP32 boards. Here it isn't in a virtual machine: the same 3.6.25 source is compiled to run directly on the Pi, so it starts in seconds and uses very little processor time. Open it from the **Tidy** menu or the Apps folder.

- Its files are in the **TidyOS Pro** folder in your home folder. That folder is its "SD card".
- Sound plays through the Pi.
- The 900 MHz radio, Coms mesh, GPS and board cloning need a real board, so those say so instead.
- It answers only on the Pi itself. To open it from other computers, run `/usr/lib/tidyos/tidyos-pro --lan`. There is no password, so only do that on a network you trust.
- New versions of it come with new versions of Tidy OS, not with Update All.

## Screenshots

| | |
|---|---|
| ![Setup without a keyboard](site/shots/setup-phone.jpg)<br>Setup without a keyboard | ![Picking games](site/shots/setup-games.jpg)<br>Picking games |
| ![Desktop](site/shots/desktop.jpg)<br>Desktop | ![Task Manager](site/shots/taskmgr.jpg)<br>Task Manager |
| ![Dusk Glider](site/shots/dusk-glider.jpg)<br>Dusk Glider | ![Sim Fish](site/shots/sim-fish.jpg)<br>Sim Fish |
| ![Overdrive](site/shots/overdrive.jpg)<br>Overdrive | ![Speed levels](site/shots/setup-pi.jpg)<br>Speed levels |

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

It has run on **one real Pi so far**, from the 5 / 500 family. Every build goes through these checks on GitHub's ARM machines:

| Check | How |
|---|---|
| Kernel, start-up screen, services | Started in an emulated Raspberry Pi 3 (the emulator has no Pi 4 or 5). The watchdog, graphics driver and first-boot resize had to be switched off there; plain Raspberry Pi OS needs the same |
| Tidy Setup opens by itself | The real image in a container, with a pretend screen |
| Account, region and apps | The whole setup with **no network**: 90+ apps, no failures |
| Desktop, menu, Task Manager, TidyOS Pro, Portal | Opened and photographed |
| Setting up from a phone | Simulated Wi-Fi: joined the Pi's network, Setup opened, home Wi-Fi saved, refused without the code |
| Ctrl+Alt+B during Setup | Real key presses with a pretend Bluetooth mouse |
| Tidy Finder | Not on the card yet: a pretend network with real copies of The Shelf, and stand-ins for the boards showing their real pages |
| Tidy Dashboard | Not on the card yet: the same window system on a PC, with a real pointer and sample weather, news and prices |
| Copying to another drive | Copied to a pretend drive and compared, but not started from it |

**Not tested:** a real Pi 4 or 400; starting from NVMe or USB; growing to fill the card; overclocking; real Wi-Fi and Bluetooth, including a real phone; the install link in Imager itself; sound; a real OLED; Tidy Finder on a real network or phone; Tidy Dashboard on a real Pi or with the live weather and news services. PiPortal and Pironman Pilot weren't installed in the tests.

## Building it

GitHub builds the image from this repository: push to the `build` branch, or run **Build Tidy OS** under Actions. Tick *release* to publish. It starts from the newest Raspberry Pi OS Desktop (64-bit).

**It keeps itself current.** Every Sunday GitHub compares the newest card with your apps, the Installer Portal and Raspberry Pi OS. If anything changed, it builds the next version, runs the checks, and releases it only if they pass. The install link then points to it. `site/apps.json` lists what the newest card holds.

| Folder | What's in it |
|---|---|
| `build/` | Makes the image |
| `overlay/` | Files added to Raspberry Pi OS: Setup, theme, start-up screen |
| `tidyos-pro/` | Makes TidyOS Pro run on Linux |
| `site/` | The install page, and the list Imager reads |
| `art/`, `tools/` | The logo and what draws it |
| `tests/` | The checks every build goes through |

Built on Raspberry Pi OS and Debian. Not made by or connected with Raspberry Pi Ltd. Programs from Debian and Raspberry Pi OS keep their own licences; their source is at [debian.org](https://www.debian.org/distrib/packages) and [archive.raspberrypi.com](https://archive.raspberrypi.com/debian/).
