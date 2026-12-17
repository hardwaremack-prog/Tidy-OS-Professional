#pragma once
#include "Arduino.h"
// settings, one small file each under ~/TidyOS Pro/.settings
class Preferences { std::string dir; bool ro = false; std::string path(const char * k) { return dir + "/" + k; } bool put(const char *, const void *, size_t); std::string get(const char *, bool & ok); public:
  bool begin(const char *, bool readOnly = false, const char * = nullptr); void end() {} bool clear(); bool remove(const char *); bool isKey(const char *); size_t freeEntries() { return 500; }
  template <class T> T num(const char * k, T d) { bool ok; std::string s = get(k, ok); if (!ok || s.size() != sizeof(T)) return d; T v; memcpy(&v, s.data(), sizeof v); return v; }
#define PN(N, T) size_t put##N(const char * k, T v) { return put(k, &v, sizeof v) ? sizeof v : 0; } T get##N(const char * k, T d = 0) { return num<T>(k, d); }
  PN(Bool, bool) PN(Char, int8_t) PN(UChar, uint8_t) PN(Short, int16_t) PN(UShort, uint16_t) PN(Int, int32_t) PN(UInt, uint32_t) PN(Long, int32_t) PN(ULong, uint32_t) PN(Long64, int64_t) PN(ULong64, uint64_t) PN(Float, float)
  size_t putString(const char * k, const std::string & v) { return put(k, v.data(), v.size()) ? v.size() : 0; } String getString(const char * k, const String & d = "") { bool ok; std::string s = get(k, ok); return ok ? String(s) : d; } size_t getString(const char * k, char * b, size_t n) { String s = getString(k); snprintf(b, n, "%s", s.c_str()); return s.size() + 1; }
  size_t putBytes(const char * k, const void * v, size_t n) { return put(k, v, n) ? n : 0; } size_t getBytes(const char * k, void * b, size_t n) { bool ok; std::string s = get(k, ok); if (!ok || s.size() > n) return 0; memcpy(b, s.data(), s.size()); return s.size(); } size_t getBytesLength(const char * k) { bool ok; return get(k, ok).size(); }
};
