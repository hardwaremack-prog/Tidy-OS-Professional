// The parts of the board a Pi does its own way: the speaker plays through the Pi, updates come with Tidy OS.
#include "config.h"
#include "core.h"
#include "p4_board.h"
#include "update.h"
#include "led.h"
#include "crashlog.h"
#include "Preferences.h"
#include <atomic>
#include <fcntl.h>
#include <mutex>
#include <signal.h>
#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>
extern char ** environ;
std::string shimRealPath(const std::string &);

// ---- the Speaker app: FluidSynth plays the MIDI
static std::mutex s_m; static pid_t s_pid = 0; static std::string s_title; static uint32_t s_t0 = 0, s_len = 0; static int s_vol = 70;
static const char * FONT = "/usr/share/sounds/sf2/default-GM.sf2"; static const char * FONT2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2";
static const char * font() { return !access(FONT, R_OK) ? FONT : !access(FONT2, R_OK) ? FONT2 : nullptr; }
static bool alive() { if (s_pid > 0) { int st; if (waitpid(s_pid, &st, WNOHANG) != 0) s_pid = 0; } return s_pid > 0; }
static void stopLocked() { if (alive()) { kill(s_pid, SIGTERM); for (int i = 0; i < 40 && alive(); ++i) usleep(25000); if (alive()) { kill(s_pid, SIGKILL); waitpid(s_pid, nullptr, 0); s_pid = 0; } } }
static uint32_t midiMs(const uint8_t * d, size_t n)        // how long the song is: every track's tempo changes, then the longest track
{
  auto be = [&](size_t o, int k) { uint32_t v = 0; while (k--) v = v << 8 | (o < n ? d[o++] : 0); return v; }; if (n < 14 || memcmp(d, "MThd", 4)) return 0; int div = be(12, 2); if (!div || div & 0x8000) return 0;
  std::vector<std::pair<uint32_t, uint32_t>> tempo{ { 0, 500000 } }; uint32_t end = 0; size_t p = 8 + be(4, 4);
  while (p + 8 <= n) { size_t e = std::min(n, p + 8 + be(p + 4, 4)), q = p + 8; bool trk = !memcmp(d + p, "MTrk", 4); p = e; if (!trk) continue; uint32_t t = 0; uint8_t run = 0;
    auto var = [&] { uint32_t v = 0; while (q < e) { uint8_t c = d[q++]; v = v << 7 | (c & 127); if (!(c & 128)) break; } return v; };
    while (q < e) { t += var(); if (q >= e) break; uint8_t s = d[q]; if (s & 128) ++q; else s = run; if (s == 0xFF) { uint8_t k = q < e ? d[q++] : 0; uint32_t l = var(); if (k == 0x51 && l == 3) tempo.push_back({ t, be(q, 3) }); q += l; } else if (s == 0xF0 || s == 0xF7) q += var(); else { run = s; q += (s >> 4) == 12 || (s >> 4) == 13 ? 1 : 2; } } end = std::max(end, t); }
  std::stable_sort(tempo.begin(), tempo.end(), [](auto & a, auto & b) { return a.first < b.first; }); double ms = 0; for (size_t i = 0; i < tempo.size(); ++i) { uint32_t a = tempo[i].first, b = i + 1 < tempo.size() ? tempo[i + 1].first : std::max(end, a); ms += (double)(b - a) * tempo[i].second / div / 1000; } return (uint32_t)ms;
}
static bool playPath(const std::string & f, const std::string & title, uint32_t len)
{
  std::lock_guard<std::mutex> l(s_m); stopLocked(); const char * sf = font(); if (!sf) return false; char g[16]; snprintf(g, sizeof g, "%.2f", s_vol / 100.0);
  const char * av[] = { "fluidsynth", "-q", "-n", "-i", "-g", g, sf, f.c_str(), nullptr }; posix_spawn_file_actions_t fa; posix_spawn_file_actions_init(&fa); for (int i = 0; i < 3; ++i) posix_spawn_file_actions_addopen(&fa, i, "/dev/null", O_RDWR, 0);
  pid_t p; bool ok = !posix_spawnp(&p, "fluidsynth", &fa, nullptr, (char **)av, environ); posix_spawn_file_actions_destroy(&fa); if (ok) { s_pid = p; s_title = title; s_t0 = millis(); s_len = len; } return ok;
}
bool p4PlayMidi(const uint8_t * d, size_t n, const char * title, bool) { std::string f = shimRealPath("/flash/playing.mid"); FILE * o = fopen(f.c_str(), "wb"); if (!o) return false; bool ok = fwrite(d, 1, n, o) == n; fclose(o); return ok && playPath(f, title ? title : "", midiMs(d, n)); }
bool p4PlayMidiFile(const std::string & path) { std::string s; FILE * f = fopen(path.c_str(), "rb"); if (!f) return false; char b[4096]; size_t n; while ((n = fread(b, 1, sizeof b, f)) > 0 && s.size() < 4 << 20) s.append(b, n); fclose(f); size_t k = path.rfind('/'); return playPath(shimRealPath(path), path.substr(k + 1), midiMs((const uint8_t *)s.data(), s.size())); }
void p4PlayTestTone() { static const uint8_t m[] = { 'M','T','h','d',0,0,0,6,0,0,0,1,0,96,'M','T','r','k',0,0,0,36, 0,0xC0,11, 0,0x90,72,100, 48,0x90,76,100, 48,0x90,79,100, 48,0x90,84,110, 120,0x80,72,0, 0,0x80,76,0, 0,0x80,79,0, 0,0xFF,0x2F,0 }; p4PlayMidi(m, sizeof m, "Test chime"); }
void p4Stop() { std::lock_guard<std::mutex> l(s_m); stopLocked(); } bool p4Playing() { std::lock_guard<std::mutex> l(s_m); return alive(); } int p4Volume() { return s_vol; } void p4SetVolume(int v) { s_vol = constrain(v, 0, 100); Preferences p; if (p.begin("pispk")) p.putInt("vol", s_vol); }      // (from the next song on)
void p4SongTime(uint32_t & pos, uint32_t & len) { std::lock_guard<std::mutex> l(s_m); len = s_len; pos = alive() ? std::min((uint32_t)(millis() - s_t0), s_len) : 0; } std::string p4SongTitle() { std::lock_guard<std::mutex> l(s_m); return s_title; }
bool p4AudioOk() { return font() != nullptr; } std::string p4AudioStatus() { return font() ? "The Pi's own sound" : "Install fluidsynth and fluid-soundfont-gm for sound"; }
void p4BoardBegin() { Preferences p; if (p.begin("pispk", true)) s_vol = p.getInt("vol", 70); atexit([] { if (s_pid > 0) kill(s_pid, SIGTERM); }); }

// ---- screen, touch, light, OLED: the Pi's own
bool p4ScreenOk() { return false; } void p4Backlight(int) {} int p4BacklightPct() { return 100; } int p4ScreenFit() { return 0; } void p4SetScreenFit(int) {} bool p4TouchOk() { return false; } void p4TouchCalibrate() {} int p4UsbKeyboards() { return 1; } void p4KbdFocus(uintptr_t, bool, int, int) {} bool p4KbdShowing() { return false; } int p4UsbMice() { return 1; }
void vgaS3SetOn(bool) {} bool vgaS3On() { return false; } void vgaS3Palette(const RGB888 *, int) {} void vgaS3Mouse(int, int) {}
void ledBegin() {} void ledReady() {} void ledSetOn(bool) {} volatile uint32_t gSdActivityMs = 0; void oledBegin() {} void oledOff() {} void oledBoot(const char *, int) {} void oledStatus(const char *, int) {}
volatile uint32_t gHeapSnap = 0, gMinHeapSnap = 0; void crashBegin() {} std::string crashText() { return ""; } void crashSave(const std::string &) {}

// ---- updates
bool updateLoaderPresent() { return false; } void updateRequest() {} bool updateRestoreColors() { return false; } bool updateModeRequested() { return false; } void updateRequestPhone() {} int updatePhoneCheck() { return -20; } void updateRun(void (*)(const char *, int)) { esp_restart(); }
namespace tidy_clone { volatile int gPct = 0; volatile bool gBusy = false, gDone = false, gOk = false; bool start(bool, bool) { return false; } bool shelfInstalled() { return false; } std::string status() { return "Only on an ESP32 board"; } std::vector<std::string> logLines() { return {}; } }
