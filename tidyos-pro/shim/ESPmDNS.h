#pragma once
#include "WiFi.h"
#include <vector>
struct MDNSResponder { struct Hit { std::string host; IPAddress ip; int port; std::string txt; }; std::vector<Hit> hits; bool begin(const char *) { return true; } void end() {} void setInstanceName(const String &) {} bool addService(const char *, const char *, int) { return true; } void addServiceTxt(const char *, const char *, const char *, const char *) {} int queryService(const char *, const char *); String hostname(int i) { return hits[i].host; } IPAddress IP(int i) { return hits[i].ip; } IPAddress address(int i) { return hits[i].ip; } int port(int i) { return hits[i].port; } String txt(int, const char *) { return ""; } bool hasTxt(int, const char *) { return false; } IPAddress queryHost(const char *, uint32_t = 2000) { return IPAddress(); } };
extern MDNSResponder MDNS;
