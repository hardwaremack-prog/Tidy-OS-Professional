"""The few lines of TidyOS Pro's source that have to differ on a Pi. Stops if one of them has moved."""
import pathlib, re, sys
src = pathlib.Path(sys.argv[1])


def sub(f, a, b, n=1):
    p = src / f; s = p.read_text(encoding="utf8")
    if s.count(a) < n: sys.exit(f"patch.py: {f} no longer has: {a[:80]}")
    p.write_text(s.replace(a, b), encoding="utf8")


sub("app/config.h", '#define TIDYOS_BOARD "ESP32-P4-WIFI6"', '#define TIDYOS_BOARD "Raspberry Pi"')
(src / "app/p4_seriallog.h").write_text("#pragma once\nvoid p4LogBegin(); void p4LogFlush();\n")


def cut(f, start, end, new):                    # swap a whole function (end = the text just after it)
    p = src / f; s = p.read_text(encoding="utf8"); a = s.find(start); b = s.find(end, a)
    if a < 0 or b < 0: sys.exit(f"patch.py: {f} no longer has: {start[:60]}")
    p.write_text(s[:a] + new + s[b:], encoding="utf8")


cut("app/net.cpp", "void netFixDns()", "// called once a second", "void netFixDns() {}\n\n")                     # the Pi looks after its own DNS
cut("app/core.cpp", "static bool mountMMC()", "\n}\n", '''static bool mountMMC()
{
  gSDWiring = "the Pi (the TidyOS Pro folder)"; s_sdMmc = true;
  return true;''')
cut("app/apps.cpp", "// one echo request;", "static void pingTaskBody(", "int linuxPing(uint32_t, int);\nstatic int pingOnce(int, uint32_t ip, uint16_t, int timeoutMs) { return linuxPing(ip, timeoutMs); }\n\n")
sub("app/apps.cpp", "ip4_addr_t a;\n  if (ip4addr_aton(h.c_str(), &a)) return a.addr;", "in_addr a;\n  if (inet_aton(h.c_str(), &a)) return a.s_addr;")
for f in ("app/apps.cpp", "app/netscan_app.h"): sub(f, "socket(AF_INET, SOCK_RAW, IPPROTO_ICMP)", "0")
sub("app/netscan_app.h", "if (sock >= 0) close(sock);", "")
cut("app/netscan_app.h", "static void arpInLwip(", "static const char * macMaker(", '''bool linuxArp(uint32_t ip, bool query, uint8_t * mac);
static bool arpRun(ArpCall & c) { c.found = linuxArp(c.ip, c.query, c.mac); return true; }

''')
cut("fabgl/fabutils.cpp", "adc1_channel_t ADC1_GPIO2Channel(", "////////", "adc1_channel_t ADC1_GPIO2Channel(gpio_num_t) { return 0; }\n\n\n")
cut("fabgl/fabutils.cpp", "void configureGPIO(", "////////", "void configureGPIO(gpio_num_t, gpio_mode_t) {}\n\n\n")
cut("fabgl/fabutils.cpp", "// getApbFrequency", "// esp_intr_alloc_pinnedToCore\n", "uint32_t getApbFrequency() { return 80000000; }\nuint32_t getCPUFrequencyMHz() { return getCpuFrequencyMhz(); }\n")
p = src / "fabgl/fabutils.cpp"; s = p.read_text(); k = s.index("DriveType FileBrowser::getDriveType(")      # card mounting and after: the "emulated" versions
p.write_text(s[:k] + s[k:].replace("#ifdef FABGL_EMULATED", "#if 1"))
sub("fabgl/fabutils.cpp", "#ifndef FABGL_EMULATED", "#if 0")
cut("fabgl/fabutils.cpp", "bool FileBrowser::getFSInfo(", "// FileBrowser\n", "bool FileBrowser::getFSInfo(DriveType, int, int64_t * total, int64_t * used) { *total = SD.totalBytes(); *used = SD.usedBytes(); return true; }\n")
sub("app/apps.cpp", "Install once from the web flasher to enable this.", "On a Pi, new versions come with Tidy OS.")

# sensible starting switches on a Pi (all still changeable in Switches and Settings)
for k, a, b in (("sdon", "false", "true"), ("oledon", "true", "false"), ("led", "true", "false"), ("gps", "true", "false"), ("shelf", "false", "true"), ("bton", "true", "false"), ("vga", "true", "false")):
    sub("app/core.cpp", f's_prefs.getBool("{k}", {a})', f's_prefs.getBool("{k}", {b})')
sub("app/core.cpp", 's_prefs.getString("ssid", "")', 's_prefs.getString("ssid", "The Pi\'s own network")')
sub("app/core.cpp", "  bootChooser();        // start-up", "  //                      start-up")            # no countdown: there's no memory to save here
sub("app/screen.cpp", "var MP=8081;", "var MP=8481;")
sub("app/fileserver.cpp", "#define FILES_PORT 8081", "#define FILES_PORT 8481")
sub("app/screen.cpp", "if(location.hostname!=home.ip&&", "if(location.hostname!='localhost'&&location.hostname!='127.0.0.1'&&location.hostname!=home.ip&&")      # no "switch Wi-Fi" bar on the Pi itself
sub("app/rf_apps.h", "The Shelf isn't installed on this board. The TidyOS Pro web flasher can add it (dual boot).", "The Shelf runs on the Pi itself: open it from the Tidy menu or the Desktop.")
