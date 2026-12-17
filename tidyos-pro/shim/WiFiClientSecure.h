#pragma once
#include "WiFi.h"
// https, done by the Pi's own OpenSSL with the system's certificates
class WiFiClientSecure : public WiFiClient { void * ssl = nullptr; bool check = true; std::string err; public: ~WiFiClientSecure(); int connect(const char *, uint16_t, int32_t ms = 10000); void setInsecure() { check = false; } void setCACert(const char *) {} void setCACertBundle(const uint8_t *, size_t = 0) {} void setHandshakeTimeout(unsigned long) {} using Print::write; size_t write(const uint8_t *, size_t) override; int available() override; int read() override; int read(uint8_t *, size_t); void stop(); uint8_t connected(); int lastError(char * b, size_t n) { snprintf(b, n, "%s", err.c_str()); return err.empty() ? 0 : -1; } operator bool() { return connected(); } };
