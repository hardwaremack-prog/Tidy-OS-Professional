// Everything TidyOS Pro gets from the ESP32, done by Linux instead: time, memory, files, network, settings.
#include "Arduino.h"
#include "WiFi.h"
#include "WiFiUdp.h"
#include "WiFiClientSecure.h"
#include "Preferences.h"
#include "FS.h"
#include "SPI.h"
#include "Wire.h"
#include "ESPmDNS.h"
#include <chrono>
#include <mutex>
#include <atomic>
#include <thread>
#include <vector>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <netdb.h>
#include <poll.h>
#include <pwd.h>
#include <signal.h>
#include <stdarg.h>
#include <sys/ioctl.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/sysinfo.h>
#include <time.h>
#include <unistd.h>
#include <utime.h>
#include <openssl/ssl.h>
#include <openssl/err.h>
#include <openssl/x509v3.h>

// ---- where its files live: ~/TidyOS Pro is the "SD card", a hidden folder in it is the board's own flash
static std::string s_home, s_hidden; static int s_port = 8480; static bool s_lan = false; static char ** s_argv;
static std::string mapPath(const char * p)
{
  auto at = [&](const char * m, const std::string & to, std::string & out) { size_t n = strlen(m); if (strncmp(p, m, n) || (p[n] && p[n] != '/')) return false; out = to + (p + n); return true; };
  std::string o; if (at("/SD", s_home, o) || at("/flash", s_hidden + "/flash", o) || at("/spiffs", s_hidden + "/flash", o)) return o; return p;
}
extern "C" {
#define W1(R, N, A, B) R __real_##N A; R __wrap_##N A B
W1(FILE *, fopen, (const char * p, const char * m), { return __real_fopen(mapPath(p).c_str(), m); })
W1(DIR *, opendir, (const char * p), { return __real_opendir(mapPath(p).c_str()); })
W1(int, stat, (const char * p, struct stat * s), { return __real_stat(mapPath(p).c_str(), s); })
W1(int, lstat, (const char * p, struct stat * s), { return __real_lstat(mapPath(p).c_str(), s); })
W1(int, mkdir, (const char * p, mode_t m), { return __real_mkdir(mapPath(p).c_str(), m); })
W1(int, rename, (const char * a, const char * b), { return __real_rename(mapPath(a).c_str(), mapPath(b).c_str()); })
W1(int, unlink, (const char * p), { return __real_unlink(mapPath(p).c_str()); })
W1(int, remove, (const char * p), { return __real_remove(mapPath(p).c_str()); })
W1(int, rmdir, (const char * p), { return __real_rmdir(mapPath(p).c_str()); })
W1(int, access, (const char * p, int m), { return __real_access(mapPath(p).c_str(), m); })
W1(int, statvfs, (const char * p, struct statvfs * s), { return __real_statvfs(mapPath(p).c_str(), s); })
W1(int, truncate, (const char * p, off_t n), { return __real_truncate(mapPath(p).c_str(), n); })
W1(int, utime, (const char * p, const struct utimbuf * t), { return __real_utime(mapPath(p).c_str(), t); })
int __real_open(const char *, int, ...); int __wrap_open(const char * p, int f, ...) { va_list a; va_start(a, f); int m = va_arg(a, int); va_end(a); return __real_open(mapPath(p).c_str(), f, m); }
}
std::string shimRealPath(const std::string & p) { return mapPath(p.c_str()); }

// ---- time, chance, memory
static const auto s_t0 = std::chrono::steady_clock::now();
extern "C" {
int64_t esp_timer_get_time(void) { return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - s_t0).count(); }
uint32_t esp_random(void) { uint32_t v; esp_fill_random(&v, 4); return v; }
void esp_fill_random(void * p, size_t n) { for (size_t k = 0; k < n;) { ssize_t r = getrandom((char *)p + k, n - k, 0); if (r > 0) k += r; } }
const char * esp_err_to_name(esp_err_t e) { return e ? "not on a Raspberry Pi" : "OK"; }
void esp_restart(void) { fprintf(stderr, "[TidyOS] restarting\n"); for (int f = 3; f < 1024; ++f) close(f); execv("/proc/self/exe", s_argv); _exit(1); }
void esp_deep_sleep_start(void) { fprintf(stderr, "[TidyOS] sleep: closing\n"); _exit(0); }
esp_reset_reason_t esp_reset_reason(void) { return ESP_RST_POWERON; }
static uint64_t boardNum() { static uint64_t v = [] { uint64_t h = 1469598103934665603ull; FILE * f = __real_fopen("/etc/machine-id", "r"); int c; while (f && (c = fgetc(f)) != EOF) h = (h ^ c) * 1099511628211ull; if (f) fclose(f); return h; }(); return v; }
esp_err_t esp_read_mac(uint8_t * m, esp_mac_type_t t) { uint64_t v = boardNum(); m[0] = 2; for (int i = 1; i < 6; ++i) m[i] = v >> (8 * i); m[5] += (int)t; return ESP_OK; }
esp_err_t esp_efuse_mac_get_default(uint8_t * m) { return esp_read_mac(m, ESP_MAC_WIFI_STA); }
uint32_t esp_cpu_get_cycle_count(void) { return (uint32_t)(esp_timer_get_time() * getCpuFrequencyMhz()); }
void esp_rom_delay_us(uint32_t u) { usleep(u); } void ets_delay_us(uint32_t u) { usleep(u); }
static size_t memK(const char * k) { FILE * f = __real_fopen("/proc/meminfo", "r"); char l[128]; size_t v = 0; while (f && fgets(l, sizeof l, f)) if (!strncmp(l, k, strlen(k))) { v = strtoull(l + strlen(k), 0, 10); break; } if (f) fclose(f); return v * 1024; }
static size_t cap(size_t v) { return std::min(v, (size_t)2000000000); }       // (the program keeps these in 32 bits)
size_t heap_caps_get_free_size(uint32_t) { return cap(memK("MemAvailable:")); } size_t heap_caps_get_total_size(uint32_t) { return cap(memK("MemTotal:")); }
size_t heap_caps_get_minimum_free_size(uint32_t c) { return heap_caps_get_free_size(c); } size_t heap_caps_get_largest_free_block(uint32_t c) { return heap_caps_get_free_size(c); } uint32_t esp_get_free_heap_size(void) { return heap_caps_get_free_size(0); }
}
uint32_t millis() { return esp_timer_get_time() / 1000; } uint32_t micros() { return esp_timer_get_time(); } void delay(uint32_t t) { vTaskDelay(t); } void delayMicroseconds(uint32_t t) { usleep(t); } void yield() { vTaskDelay(0); }
static long numFile(const char * p) { FILE * f = __real_fopen(p, "r"); long v = 0; if (f) { if (fscanf(f, "%ld", &v) != 1) v = 0; fclose(f); } return v; }
float temperatureRead() { return numFile("/sys/class/thermal/thermal_zone0/temp") / 1000.0f; }
uint32_t getCpuFrequencyMhz() { long v = numFile("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"); return v ? v / 1000 : 1000; }
void configTime(long, int, const char *, const char *, const char *) {}                  // the Pi keeps its own clock
void configTzTime(const char * tz, const char *, const char *, const char *) {}
bool getLocalTime(struct tm * t, uint32_t) { time_t n = time(nullptr); localtime_r(&n, t); return true; }
size_t shim_strlcpy(char * d, const char * s, size_t n) { size_t l = strlen(s); if (n) { size_t k = std::min(l, n - 1); memcpy(d, s, k); d[k] = 0; } return l; }
size_t shim_strlcat(char * d, const char * s, size_t n) { size_t l = strnlen(d, n); return l + shim_strlcpy(d + l, s, n - l); }
extern "C" { int __real_settimeofday(const struct timeval *, const struct timezone *); int __wrap_settimeofday(const struct timeval *, const struct timezone *) { return 0; } }    // never change the Pi's clock

// ---- Arduino odds and ends
HardwareSerial Serial, Serial1; EspClass ESP; WiFiClass WiFi; SPIClass SPI; TwoWire Wire, Wire1; MDNSResponder MDNS; fs::FS FFat("/flash"), SD_MMC("/SD"), SD("/SD"), SPIFFS("/flash");
size_t Print::printf(const char * f, ...) { char b[512]; va_list a, c; va_start(a, f); va_copy(c, a); int n = vsnprintf(b, sizeof b, f, a); va_end(a); size_t r; if (n < (int)sizeof b) r = write((uint8_t *)b, std::max(n, 0)); else { std::string s(n + 1, 0); vsnprintf(&s[0], n + 1, f, c); r = write((uint8_t *)s.data(), n); } va_end(c); return r; }
size_t Stream::readBytes(uint8_t * b, size_t n) { size_t k = 0; uint32_t t = millis(); while (k < n && millis() - t < to) { int c = read(); if (c < 0) delay(1); else { b[k++] = c; t = millis(); } } return k; }
String Stream::readStringUntil(char e) { String s; uint32_t t = millis(); while (millis() - t < to) { int c = read(); if (c < 0) { delay(1); continue; } if (c == e) break; s += (char)c; t = millis(); } return s; }
String Stream::readString() { String s; uint32_t t = millis(); while (millis() - t < to) { int c = read(); if (c < 0) { delay(1); continue; } s += (char)c; t = millis(); } return s; }
bool IPAddress::fromString(const char * s) { in_addr x; if (inet_pton(AF_INET, s, &x) != 1) return false; a = x.s_addr; return true; }
String IPAddress::toString() const { char b[20]; snprintf(b, sizeof b, "%u.%u.%u.%u", a & 255, a >> 8 & 255, a >> 16 & 255, a >> 24); return b; }
uint32_t EspClass::getFreeHeap() { return heap_caps_get_free_size(0); } uint32_t EspClass::getHeapSize() { return heap_caps_get_total_size(0); } uint64_t EspClass::getEfuseMac() { uint8_t m[8] = {}; esp_read_mac(m, ESP_MAC_WIFI_STA); uint64_t v = 0; memcpy(&v, m, 6); return v; }
const char * EspClass::getChipModel() { static char b[80]; if (!b[0]) { FILE * f = __real_fopen("/proc/device-tree/model", "r"); if (!f || !fgets(b, sizeof b, f)) strcpy(b, "Linux"); if (f) fclose(f); } return b; }
int EspClass::getChipCores() { return std::thread::hardware_concurrency(); } const char * EspClass::getSdkVersion() { return "Linux"; }
namespace fs { uint64_t FS::totalBytes() { struct statvfs s; return __wrap_statvfs(at, &s) ? 0 : (uint64_t)s.f_blocks * s.f_frsize; } uint64_t FS::usedBytes() { struct statvfs s; return __wrap_statvfs(at, &s) ? 0 : (uint64_t)(s.f_blocks - s.f_bavail) * s.f_frsize; }
bool FS::exists(const char * p) { struct stat s; return !__wrap_stat((std::string(at) + p).c_str(), &s); } bool FS::remove(const char * p) { return !__wrap_unlink((std::string(at) + p).c_str()); } }

// ---- settings
bool Preferences::begin(const char * n, bool r, const char *) { ro = r; __real_mkdir((s_hidden + "/settings").c_str(), 0700); dir = s_hidden + "/settings/" + n; struct stat s; if (__real_stat(dir.c_str(), &s)) { if (r) return false; __real_mkdir(dir.c_str(), 0700); } return true; }
bool Preferences::put(const char * k, const void * v, size_t n) { if (ro || dir.empty()) return false; std::string t = path(k) + ".new"; FILE * f = __real_fopen(t.c_str(), "wb"); if (!f) return false; bool ok = fwrite(v, 1, n, f) == n; ok &= !fclose(f); return ok && !__real_rename(t.c_str(), path(k).c_str()); }
std::string Preferences::get(const char * k, bool & ok) { std::string s; FILE * f = dir.empty() ? nullptr : __real_fopen(path(k).c_str(), "rb"); ok = f; if (f) { char b[512]; size_t n; while ((n = fread(b, 1, sizeof b, f)) > 0) s.append(b, n); fclose(f); } return s; }
bool Preferences::isKey(const char * k) { return !__real_access(path(k).c_str(), F_OK); } bool Preferences::remove(const char * k) { return !ro && !__real_unlink(path(k).c_str()); }
bool Preferences::clear() { DIR * d = ro ? nullptr : __real_opendir(dir.c_str()); if (!d) return false; while (dirent * e = readdir(d)) if (e->d_name[0] != '.') __real_unlink(path(e->d_name).c_str()); closedir(d); return true; }

// ---- the network
static bool netInfo(IPAddress & ip, IPAddress & mask, std::string & ifn)
{
  static std::mutex m; static uint32_t at = 0; static bool ok = false; static IPAddress i, k; static std::string n; std::lock_guard<std::mutex> l(m);
  if (!at || millis() - at > 3000) { at = millis() | 1; ok = false; ifaddrs * a = nullptr; getifaddrs(&a); int best = -1;
    for (ifaddrs * p = a; p; p = p->ifa_next) { if (!p->ifa_addr || p->ifa_addr->sa_family != AF_INET || !(p->ifa_flags & IFF_UP) || (p->ifa_flags & IFF_LOOPBACK)) continue; std::string q = p->ifa_name; int s = q[0] == 'e' ? 3 : q[0] == 'w' ? 2 : 0; if (s > best) { best = s; ok = true; n = q; i = IPAddress(((sockaddr_in *)p->ifa_addr)->sin_addr.s_addr); k = p->ifa_netmask ? IPAddress(((sockaddr_in *)p->ifa_netmask)->sin_addr.s_addr) : IPAddress(255, 255, 255, 0); } } freeifaddrs(a); }
  ip = i; mask = k; ifn = n; return ok;
}
wl_status_t WiFiClass::status() { return WL_CONNECTED; }        // (no network? Then only the apps that need one say so)
IPAddress WiFiClass::localIP() { IPAddress a, b; std::string n; return netInfo(a, b, n) ? a : IPAddress(127, 0, 0, 1); } IPAddress WiFiClass::subnetMask() { IPAddress a, b; std::string n; netInfo(a, b, n); return b; } IPAddress WiFiClass::broadcastIP() { return IPAddress((uint32_t)localIP() | ~(uint32_t)subnetMask()); }
IPAddress WiFiClass::gatewayIP() { FILE * f = __real_fopen("/proc/net/route", "r"); char l[256], n[32]; unsigned d, g; IPAddress r; while (f && fgets(l, sizeof l, f)) if (sscanf(l, "%31s %x %x", n, &d, &g) == 3 && d == 0 && g) { r = IPAddress(g); break; } if (f) fclose(f); return r; } IPAddress WiFiClass::dnsIP(int) { return gatewayIP(); }
String WiFiClass::macAddress() { uint8_t m[6]; macAddress(m); char b[20]; snprintf(b, sizeof b, "%02X:%02X:%02X:%02X:%02X:%02X", m[0], m[1], m[2], m[3], m[4], m[5]); return b; } uint8_t * WiFiClass::macAddress(uint8_t * m) { esp_read_mac(m, ESP_MAC_WIFI_STA); return m; }
String WiFiClass::SSID() { IPAddress a, b; std::string n; if (!netInfo(a, b, n)) return ""; return n[0] == 'w' ? "Pi's Wi-Fi" : "Pi's network"; }
int32_t WiFiClass::RSSI() { FILE * f = __real_fopen("/proc/net/wireless", "r"); char l[200]; float q, v = 0; while (f && fgets(l, sizeof l, f)) if (sscanf(l, " %*[^:]: %*x %f. %f", &q, &v) == 2) break; if (f) fclose(f); return v ? (int)v : -50; }
const char * WiFiClass::getHostname() { static char b[65]; gethostname(b, 64); return b; }
static bool resolve(const char * h, in_addr & o) { addrinfo q = {}, * r = nullptr; q.ai_family = AF_INET; if (getaddrinfo(h, nullptr, &q, &r) || !r) return false; o = ((sockaddr_in *)r->ai_addr)->sin_addr; freeaddrinfo(r); return true; }
int WiFiClass::hostByName(const char * h, IPAddress & a) { in_addr x; if (!resolve(h, x)) return 0; a = IPAddress(x.s_addr); return 1; }
struct WiFiClient::Sock { int fd; explicit Sock(int f) : fd(f) {} Sock(const Sock &) = delete; ~Sock() { if (fd >= 0) ::close(fd); } };
WiFiClient::WiFiClient(int fd) : s(std::make_shared<Sock>(fd)) {}
int WiFiClient::fd() const { return s ? s->fd : -1; } void WiFiClient::setNoDelay(bool v) { int o = v; if (s) setsockopt(s->fd, IPPROTO_TCP, TCP_NODELAY, &o, sizeof o); }
int WiFiClient::connect(IPAddress ip, uint16_t port, int32_t ms)
{
  s.reset(); int f = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0); if (f < 0) return 0; fcntl(f, F_SETFL, O_NONBLOCK); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(port); a.sin_addr.s_addr = (uint32_t)ip;
  int e = 0; socklen_t n = sizeof e; pollfd p = { f, POLLOUT }; if (::connect(f, (sockaddr *)&a, sizeof a) && (errno != EINPROGRESS || poll(&p, 1, ms) != 1 || getsockopt(f, SOL_SOCKET, SO_ERROR, &e, &n) || e)) { ::close(f); return 0; } s = std::make_shared<Sock>(f); return 1;
}
int WiFiClient::connect(const char * h, uint16_t port, int32_t ms) { in_addr x; return resolve(h, x) ? connect(IPAddress(x.s_addr), port, ms) : 0; }
size_t WiFiClient::write(const uint8_t * b, size_t n) { if (!s) return 0; size_t k = 0; while (k < n) { ssize_t r = send(s->fd, b + k, n - k, MSG_NOSIGNAL | MSG_DONTWAIT); if (r > 0) { k += r; continue; } if (r < 0 && (errno == EAGAIN || errno == EINTR)) { pollfd p = { s->fd, POLLOUT }; if (poll(&p, 1, 8000) == 1) continue; } break; } return k; }
int WiFiClient::available() { int n = 0; return s && !ioctl(s->fd, FIONREAD, &n) ? n : 0; } int WiFiClient::read(uint8_t * b, size_t n) { if (!s) return -1; ssize_t r = recv(s->fd, b, n, MSG_DONTWAIT); return r > 0 ? r : -1; } int WiFiClient::read() { uint8_t c; return read(&c, 1) == 1 ? c : -1; } int WiFiClient::peek() { uint8_t c; return s && recv(s->fd, &c, 1, MSG_PEEK | MSG_DONTWAIT) == 1 ? c : -1; }
uint8_t WiFiClient::connected() { if (!s) return 0; uint8_t c; ssize_t r = recv(s->fd, &c, 1, MSG_PEEK | MSG_DONTWAIT); return r > 0 || (r < 0 && (errno == EAGAIN || errno == EINTR)); } void WiFiClient::stop() { if (s) shutdown(s->fd, SHUT_RDWR); s.reset(); }
IPAddress WiFiClient::remoteIP() const { sockaddr_in a = {}; socklen_t n = sizeof a; if (s) getpeername(s->fd, (sockaddr *)&a, &n); return IPAddress(a.sin_addr.s_addr); } uint16_t WiFiClient::remotePort() const { sockaddr_in a = {}; socklen_t n = sizeof a; if (s) getpeername(s->fd, (sockaddr *)&a, &n); return ntohs(a.sin_port); } IPAddress WiFiClient::localIP() const { sockaddr_in a = {}; socklen_t n = sizeof a; if (s) getsockname(s->fd, (sockaddr *)&a, &n); return IPAddress(a.sin_addr.s_addr); }
void WiFiServer::begin(uint16_t p)
{
  if (p) port = p; end(); fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0); int o = 1; setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &o, sizeof o); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_addr.s_addr = s_lan ? INADDR_ANY : htonl(INADDR_LOOPBACK);
  a.sin_port = htons(port == 80 ? s_port : port == 81 ? s_port + 1 : port); if (bind(fd, (sockaddr *)&a, sizeof a) || listen(fd, 16)) { fprintf(stderr, "[TidyOS] port %d is in use\n", ntohs(a.sin_port)); if (port == 80) _exit(3); ::close(fd); fd = -1; }
}
void WiFiServer::end() { if (fd >= 0) ::close(fd); fd = -1; if (nextFd >= 0) ::close(nextFd); nextFd = -1; } bool WiFiServer::hasClient() { if (nextFd < 0 && fd >= 0) nextFd = accept4(fd, nullptr, nullptr, SOCK_CLOEXEC); return nextFd >= 0; } WiFiClient WiFiServer::available() { if (!hasClient()) return WiFiClient(); int f = nextFd; nextFd = -1; return WiFiClient(f); }
uint8_t WiFiUDP::begin(uint16_t p) { stop(); fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0); int o = 1; setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &o, sizeof o); setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &o, sizeof o); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(p); return !bind(fd, (sockaddr *)&a, sizeof a); }
uint8_t WiFiUDP::beginMulticast(IPAddress g, uint16_t p) { if (!begin(p)) return 0; ip_mreq m = {}; m.imr_multiaddr.s_addr = (uint32_t)g; return !setsockopt(fd, IPPROTO_IP, IP_ADD_MEMBERSHIP, &m, sizeof m); } void WiFiUDP::stop() { if (fd >= 0) ::close(fd); fd = -1; } int WiFiUDP::beginPacket(IPAddress i, uint16_t p) { if (fd < 0) begin(0); to_ = i; toPort = p; out.clear(); return 1; } int WiFiUDP::beginPacket(const char * h, uint16_t p) { in_addr x; return resolve(h, x) ? beginPacket(IPAddress(x.s_addr), p) : 0; }
int WiFiUDP::endPacket() { sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(toPort); a.sin_addr.s_addr = (uint32_t)to_; return sendto(fd, out.data(), out.size(), 0, (sockaddr *)&a, sizeof a) == (ssize_t)out.size(); } int WiFiUDP::parsePacket() { char b[2048]; sockaddr_in a = {}; socklen_t n = sizeof a; ssize_t r = fd < 0 ? -1 : recvfrom(fd, b, sizeof b, 0, (sockaddr *)&a, &n); if (r <= 0) return 0; in.assign(b, r); pos = 0; from = IPAddress(a.sin_addr.s_addr); fromPort = ntohs(a.sin_port); return r; } int WiFiUDP::read(uint8_t * b, size_t n) { n = std::min(n, in.size() - pos); memcpy(b, in.data() + pos, n); pos += n; return n; }
static SSL_CTX * tls() { static SSL_CTX * c = [] { SSL_CTX * x = SSL_CTX_new(TLS_client_method()); SSL_CTX_set_default_verify_paths(x); SSL_CTX_set_min_proto_version(x, TLS1_2_VERSION); return x; }(); return c; }
WiFiClientSecure::~WiFiClientSecure() { stop(); } void WiFiClientSecure::stop() { if (ssl) { SSL_free((SSL *)ssl); ssl = nullptr; } WiFiClient::stop(); }
int WiFiClientSecure::connect(const char * h, uint16_t p, int32_t ms) { stop(); err.clear(); if (!WiFiClient::connect(h, p, ms)) { err = "couldn't connect"; return 0; } fcntl(fd(), F_SETFL, 0); timeval t = { 12, 0 }; setsockopt(fd(), SOL_SOCKET, SO_RCVTIMEO, &t, sizeof t); setsockopt(fd(), SOL_SOCKET, SO_SNDTIMEO, &t, sizeof t); SSL * x = SSL_new(tls()); ssl = x; SSL_set_fd(x, fd()); SSL_set_tlsext_host_name(x, h); if (check) { SSL_set1_host(x, h); SSL_set_verify(x, SSL_VERIFY_PEER, nullptr); } if (SSL_connect(x) != 1) { const char * r = ERR_reason_error_string(ERR_get_error()); err = r ? r : "no secure connection"; stop(); return 0; } return 1; }
size_t WiFiClientSecure::write(const uint8_t * b, size_t n) { size_t k = 0; while (ssl && k < n) { int r = SSL_write((SSL *)ssl, b + k, n - k); if (r <= 0) break; k += r; } return k; } int WiFiClientSecure::available() { if (!ssl) return 0; int n = SSL_pending((SSL *)ssl); if (n) return n; if (WiFiClient::available()) { uint8_t c; SSL_peek((SSL *)ssl, &c, 1); return SSL_pending((SSL *)ssl); } return 0; }
int WiFiClientSecure::read(uint8_t * b, size_t n) { if (!available()) return -1; int r = SSL_read((SSL *)ssl, b, n); return r > 0 ? r : -1; } int WiFiClientSecure::read() { uint8_t c; return read(&c, 1) == 1 ? c : -1; } uint8_t WiFiClientSecure::connected() { return ssl && (SSL_pending((SSL *)ssl) || WiFiClient::connected()); }
int MDNSResponder::queryService(const char * s, const char * p) { hits.clear(); std::string c = std::string("timeout 4 avahi-browse -rptk _") + s + "._" + p + " 2>/dev/null"; for (char ch : std::string(s) + p) if (!isalnum((unsigned char)ch) && ch != '-') return 0; FILE * f = popen(c.c_str(), "r"); char l[1024]; while (f && fgets(l, sizeof l, f)) { if (l[0] != '=') continue; std::vector<std::string> v; std::string t = l; size_t a = 0, b; while ((b = t.find(';', a)) != std::string::npos) { v.push_back(t.substr(a, b - a)); a = b + 1; } if (v.size() < 9 || v[2] != "IPv4") continue; Hit h; h.host = v[6].substr(0, v[6].find(".local")); h.ip.fromString(v[7].c_str()); h.port = atoi(v[8].c_str()); hits.push_back(h); } if (f) pclose(f); return hits.size(); }

// ---- start
void setup(); void loop();
int main(int argc, char ** argv)
{
  s_argv = argv; const char * h = getenv("TIDYOS_HOME"); std::string home = getenv("HOME") ? getenv("HOME") : getpwuid(getuid())->pw_dir; s_home = h ? h : home + "/TidyOS Pro"; s_hidden = s_home + "/.board";
  for (int i = 1; i < argc; ++i) { if (!strcmp(argv[i], "--lan")) s_lan = true; else if (!strcmp(argv[i], "--port") && i + 1 < argc) s_port = atoi(argv[++i]); else { printf("tidyos-pro [--port 8480] [--lan]\nTidyOS Pro on the Pi: open http://localhost:8480. Files are in ~/TidyOS Pro.\n--lan lets other computers on your network open it too (there's no password).\n"); return 0; } }
  signal(SIGPIPE, SIG_IGN); signal(SIGCHLD, SIG_DFL);
  __real_mkdir(s_home.c_str(), 0755); __real_mkdir(s_hidden.c_str(), 0700); __real_mkdir((s_hidden + "/flash").c_str(), 0700);
  setup(); for (;;) loop();
}

// ---- ping and "who is there" without being root
#include <netinet/ip_icmp.h>
int linuxPing(uint32_t ip, int ms)
{
  int f = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, IPPROTO_ICMP); if (f < 0) return -1; static std::atomic<uint16_t> seq{ 1 }; icmphdr h = {}; h.type = ICMP_ECHO; h.un.echo.sequence = htons(seq++); char b[sizeof h + 32] = {}; memcpy(b, &h, sizeof h); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_addr.s_addr = ip; int64_t t0 = esp_timer_get_time(); int r = -1;
  if (sendto(f, b, sizeof b, 0, (sockaddr *)&a, sizeof a) > 0) for (;;) { int left = ms - (int)((esp_timer_get_time() - t0) / 1000); pollfd p = { f, POLLIN }; if (left <= 0 || poll(&p, 1, left) <= 0) break; char in[256]; if (recv(f, in, sizeof in, 0) < (int)sizeof h) break; icmphdr * q = (icmphdr *)in; if (q->type == ICMP_ECHOREPLY && q->un.echo.sequence == h.un.echo.sequence) { r = std::max(1, (int)((esp_timer_get_time() - t0) / 1000)); break; } }
  ::close(f); return r;
}
bool linuxArp(uint32_t ip, bool query, uint8_t * mac)
{
  if (!query) { int f = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0); sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons(9); a.sin_addr.s_addr = ip; sendto(f, "", 0, MSG_DONTWAIT, (sockaddr *)&a, sizeof a); ::close(f); return true; }
  FILE * f = __real_fopen("/proc/net/arp", "r"); char l[256], i[32], m[32]; unsigned t, g; bool ok = false; while (f && fgets(l, sizeof l, f)) { if (sscanf(l, "%31s %x %x %31s", i, &t, &g, m) != 4 || !(g & 2) || inet_addr(i) != ip) continue; unsigned v[6]; if (sscanf(m, "%x:%x:%x:%x:%x:%x", v, v + 1, v + 2, v + 3, v + 4, v + 5) == 6) { for (int k = 0; k < 6; ++k) mac[k] = v[k]; ok = true; } break; } if (f) fclose(f); return ok;
}
