// The Arduino calls TidyOS Pro makes, answered by Linux.
#pragma once
#include "esp_all.h"
#include "freertos/FreeRTOS.h"
#include <math.h>
#include <ctype.h>
#include <sys/types.h>
#include <sys/socket.h>
#define WIFI_TASK_CORE_ID 0
#define APB_CLK_FREQ 80000000
#ifdef __cplusplus
#include <algorithm>
#include <functional>
#include <memory>
#include <string>
#define F(x) x
#define PROGMEM
#define PSTR(x) x
#define HIGH 1
#define LOW 0
#define INPUT 1
#define OUTPUT 3
#define INPUT_PULLUP 5
#define INPUT_PULLDOWN 9
#define LED_BUILTIN 2
#define PI 3.1415926535897932384626433832795
#define FSPI 1
#define HSPI 2
#define VSPI 3
#define SET_LOOP_TASK_STACK_SIZE(x) struct ShimNoStack
#define constrain(x, a, b) ((x) < (a) ? (a) : (x) > (b) ? (b) : (x))
typedef uint8_t byte;
uint32_t millis(); uint32_t micros(); void delay(uint32_t); void delayMicroseconds(uint32_t); void yield();
inline void pinMode(int, int) {} inline void digitalWrite(int, int) {} inline int digitalRead(int) { return 1; }
inline int analogRead(int) { return 0; } inline uint32_t analogReadMilliVolts(int) { return 0; } inline void analogSetPinAttenuation(int, int) {}
inline bool ledcAttach(int, int, int) { return true; } inline void ledcWrite(int, int) {} inline void ledcOutputInvert(int, bool) {} inline void ledcDetach(int) {}
inline void attachInterrupt(int, void (*)(), int) {} inline void detachInterrupt(int) {} inline int digitalPinToInterrupt(int p) { return p; }
inline void randomSeed(unsigned long) {} inline long random(long n) { return n > 0 ? esp_random() % n : 0; } inline long random(long a, long b) { return b > a ? a + esp_random() % (b - a) : a; }
float temperatureRead(); uint32_t getCpuFrequencyMhz(); inline bool setCpuFrequencyMhz(uint32_t) { return true; }
void configTime(long, int, const char *, const char * = nullptr, const char * = nullptr); void configTzTime(const char *, const char *, const char * = nullptr, const char * = nullptr);
bool getLocalTime(struct tm *, uint32_t = 5000); inline bool psramFound() { return true; } inline void disableCore0WDT() {} inline void enableCore0WDT() {} inline void disableLoopWDT() {}
#ifndef strlcpy
size_t shim_strlcpy(char *, const char *, size_t); size_t shim_strlcat(char *, const char *, size_t);
#if !defined(__GLIBC_PREREQ) || !__GLIBC_PREREQ(2, 38)
#define strlcpy shim_strlcpy
#define strlcat shim_strlcat
#endif
#endif
class String : public std::string {
public:
  String() {} String(const char * s) : std::string(s ? s : "") {} String(const std::string & s) : std::string(s) {} String(char c) : std::string(1, c) {}
  String(int v) : std::string(std::to_string(v)) {} String(unsigned v) : std::string(std::to_string(v)) {} String(long v) : std::string(std::to_string(v)) {} String(unsigned long v) : std::string(std::to_string(v)) {}
  String(double v, int d = 2) { char b[48]; snprintf(b, sizeof b, "%.*f", d, v); assign(b); }
  int toInt() const { return atoi(c_str()); } float toFloat() const { return atof(c_str()); } bool isEmpty() const { return empty(); }
  int indexOf(const char * s, int f = 0) const { size_t p = find(s, f); return p == npos ? -1 : (int)p; } int indexOf(char c, int f = 0) const { size_t p = find(c, f); return p == npos ? -1 : (int)p; }
  String substring(int a, int b = -1) const { return b < 0 ? String(substr(std::min((size_t)a, size()))) : String(substr(std::min((size_t)a, size()), b - a)); }
  bool startsWith(const char * s) const { return rfind(s, 0) == 0; } bool endsWith(const char * s) const { size_t n = strlen(s); return size() >= n && !compare(size() - n, n, s); }
  bool equalsIgnoreCase(const String & o) const { return !strcasecmp(c_str(), o.c_str()); } void toLowerCase() { for (auto & c : *this) c = tolower(c); }
  void remove(int i, int n = -1) { if (i < (int)size()) erase(i, n < 0 ? npos : n); } void trim() { while (!empty() && isspace((unsigned char)back())) pop_back(); while (!empty() && isspace((unsigned char)front())) erase(0, 1); }
};
class IPAddress {
  uint32_t a = 0;                                           // first number in the lowest byte, as on the ESP32
public:
  IPAddress() {} IPAddress(uint32_t v) : a(v) {} IPAddress(int p, int q, int r, int s) : a((uint32_t)p | q << 8 | r << 16 | (uint32_t)s << 24) {}
  operator uint32_t() const { return a; } uint8_t operator[](int i) const { return a >> (8 * i); } uint8_t & operator[](int i) { return ((uint8_t *)&a)[i]; }
  bool fromString(const char *); bool fromString(const String & s) { return fromString(s.c_str()); } String toString() const;
};
class Print { public:
  virtual ~Print() {} virtual size_t write(const uint8_t *, size_t) = 0; virtual size_t write(uint8_t c) { return write(&c, 1); } size_t write(const char * s) { return write((const uint8_t *)s, strlen(s)); } size_t write(const char * s, size_t n) { return write((const uint8_t *)s, n); }
  size_t print(const std::string & s) { return write(s.data(), s.size()); } size_t print(const char * s) { return write(s); } size_t print(int v) { return print(std::to_string(v)); } size_t print(const IPAddress & i) { return print(i.toString()); }
  template <class T> size_t println(const T & v) { size_t n = print(v); return n + write("\n"); } size_t println() { return write("\n"); }
  size_t printf(const char *, ...) __attribute__((format(printf, 2, 3)));
};
class Stream : public Print { public: virtual int available() = 0; virtual int read() = 0; virtual int peek() { return -1; } virtual void flush() {} unsigned long to = 1000; void setTimeout(unsigned long t) { to = t; } String readStringUntil(char); String readString(); size_t readBytes(uint8_t *, size_t); size_t readBytes(char * b, size_t n) { return readBytes((uint8_t *)b, n); } };
class HardwareSerial : public Stream { public: HardwareSerial(int = 0) {} void begin(unsigned long, int = 0, int = -1, int = -1) {} void end() {} void setRxBufferSize(size_t) {} void setTxTimeoutMs(int) {} void setDebugOutput(bool) {} using Print::write; size_t write(const uint8_t * b, size_t n) override { return fwrite(b, 1, n, stderr); } int available() override { return 0; } int read() override { return -1; } operator bool() const { return true; } };
extern HardwareSerial Serial, Serial1; typedef HardwareSerial HWCDC;
#define SERIAL_8N1 0
struct EspClass {
  uint32_t getFreeHeap(); uint32_t getHeapSize(); uint32_t getMinFreeHeap() { return getFreeHeap(); } uint32_t getMaxAllocHeap() { return getFreeHeap(); } uint32_t getFreePsram() { return getFreeHeap(); } uint32_t getPsramSize() { return getHeapSize(); }
  void restart() { esp_restart(); } uint64_t getEfuseMac(); const char * getChipModel(); int getChipRevision() { return 0; } int getChipCores(); uint32_t getCpuFreqMHz() { return getCpuFrequencyMhz(); } const char * getSdkVersion();
  uint32_t getFlashChipSize() { return 0; } uint32_t getFlashChipSpeed() { return 0; } uint32_t getSketchSize() { return 0; } uint32_t getFreeSketchSpace() { return 0; } uint32_t getCycleCount() { return esp_cpu_get_cycle_count(); } String getSketchMD5() { return ""; }
};
extern EspClass ESP;
#endif
