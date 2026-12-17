#pragma once
#include "Arduino.h"
#include "SPI.h"
namespace fs { struct FS { const char * at; FS(const char * a) : at(a) {} bool begin(bool = false, const char * = nullptr, int = 5, const char * = nullptr) { return true; } bool begin(const char *, bool = false, bool = false, int = 0, int = 5) { return true; } bool begin(int, SPIClass &, uint32_t, const char *, int) { return true; } void end() {} bool format(bool = false, char * = nullptr) { return false; } uint64_t totalBytes(); uint64_t usedBytes(); uint64_t freeBytes() { return totalBytes() - usedBytes(); } uint64_t cardSize() { return totalBytes(); } int cardType() { return 3; } bool exists(const char *); bool remove(const char *); bool setPins(int, int, int, int = -1, int = -1, int = -1) { return true; } }; }
#define CARD_NONE 0
extern fs::FS FFat, SD_MMC, SD, SPIFFS;
#define SDMMC_FREQ_DEFAULT 20000
#define SDMMC_FREQ_HIGHSPEED 40000
#define BOARD_MAX_SDMMC_FREQ 40000
