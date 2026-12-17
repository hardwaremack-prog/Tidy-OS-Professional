// The ESP-IDF calls TidyOS Pro makes, answered by Linux.
#pragma once
#include "sdkconfig.h"
#include "esp_idf_version.h"
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#ifndef IRAM_ATTR
#define IRAM_ATTR
#define DRAM_ATTR
#define RTC_DATA_ATTR
#define RTC_NOINIT_ATTR
#define EXT_RAM_BSS_ATTR
#define EXT_RAM_ATTR
#endif
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_FAIL -1
#define ESP_ERR_NO_MEM 0x101
#define ESP_ERR_INVALID_ARG 0x102
#define ESP_ERR_INVALID_STATE 0x103
#define ESP_ERR_NOT_FOUND 0x105
#define ESP_ERR_TIMEOUT 0x107
#define ESP_ERROR_CHECK(x) (void)(x)
#ifdef __cplusplus
extern "C" {
#endif
const char * esp_err_to_name(esp_err_t);
uint32_t esp_random(void);
void esp_fill_random(void *, size_t);
int64_t esp_timer_get_time(void);
void esp_restart(void);
typedef enum { ESP_RST_UNKNOWN, ESP_RST_POWERON, ESP_RST_EXT, ESP_RST_SW, ESP_RST_PANIC, ESP_RST_INT_WDT, ESP_RST_TASK_WDT, ESP_RST_WDT, ESP_RST_DEEPSLEEP, ESP_RST_BROWNOUT, ESP_RST_SDIO } esp_reset_reason_t;
esp_reset_reason_t esp_reset_reason(void);
typedef enum { ESP_MAC_WIFI_STA, ESP_MAC_WIFI_SOFTAP, ESP_MAC_BT, ESP_MAC_ETH, ESP_MAC_BASE, ESP_MAC_EFUSE_FACTORY } esp_mac_type_t;
esp_err_t esp_read_mac(uint8_t *, esp_mac_type_t);
esp_err_t esp_efuse_mac_get_default(uint8_t *);
uint32_t esp_cpu_get_cycle_count(void);
uint32_t esp_get_free_heap_size(void);
void esp_rom_delay_us(uint32_t);
void ets_delay_us(uint32_t);
void esp_deep_sleep_start(void);
// memory
#define MALLOC_CAP_8BIT 4
#define MALLOC_CAP_32BIT 2
#define MALLOC_CAP_DMA 8
#define MALLOC_CAP_SPIRAM 1024
#define MALLOC_CAP_INTERNAL 2048
#define MALLOC_CAP_DEFAULT 4096
static inline void * heap_caps_malloc(size_t n, uint32_t c) { (void)c; return malloc(n); }
static inline void * heap_caps_calloc(size_t a, size_t b, uint32_t c) { (void)c; return calloc(a, b); }
static inline void * heap_caps_realloc(void * p, size_t n, uint32_t c) { (void)c; return realloc(p, n); }
static inline void * heap_caps_aligned_alloc(size_t a, size_t n, uint32_t c) { (void)c; void * p = 0; return posix_memalign(&p, a < 8 ? 8 : a, n) ? 0 : p; }
static inline void heap_caps_free(void * p) { free(p); }
size_t heap_caps_get_free_size(uint32_t);
size_t heap_caps_get_total_size(uint32_t);
size_t heap_caps_get_minimum_free_size(uint32_t);
size_t heap_caps_get_largest_free_block(uint32_t);
static inline bool heap_caps_check_integrity_all(bool p) { (void)p; return true; }
static inline void * ps_malloc(size_t n) { return malloc(n); }
// flash parts and updates: the Pi has none, so these say "not found" and the apps say so politely
typedef struct { int type, subtype; uint32_t address, size, erase_size; char label[17]; } esp_partition_t;
typedef void * esp_partition_iterator_t;
typedef int esp_partition_type_t; typedef int esp_partition_subtype_t;
enum { ESP_PARTITION_TYPE_APP = 0, ESP_PARTITION_TYPE_DATA = 1, ESP_PARTITION_TYPE_ANY = 255, ESP_PARTITION_SUBTYPE_ANY = 255, ESP_PARTITION_SUBTYPE_APP_FACTORY = 0, ESP_PARTITION_SUBTYPE_APP_OTA_0 = 16,
  ESP_PARTITION_SUBTYPE_APP_OTA_1 = 17, ESP_PARTITION_SUBTYPE_DATA_FAT = 0x81, ESP_PARTITION_SUBTYPE_DATA_SPIFFS = 0x82, ESP_PARTITION_SUBTYPE_DATA_OTA = 0, ESP_PARTITION_SUBTYPE_DATA_COREDUMP = 3, ESP_PARTITION_SUBTYPE_DATA_NVS = 2 };
static inline const esp_partition_t * esp_partition_find_first(int a, int b, const char * l) { (void)a; (void)b; (void)l; return 0; }
static inline esp_partition_iterator_t esp_partition_find(int a, int b, const char * l) { (void)a; (void)b; (void)l; return 0; }
static inline const esp_partition_t * esp_partition_get(esp_partition_iterator_t i) { (void)i; return 0; }
static inline esp_partition_iterator_t esp_partition_next(esp_partition_iterator_t i) { (void)i; return 0; }
static inline void esp_partition_iterator_release(esp_partition_iterator_t i) { (void)i; }
static inline esp_err_t esp_partition_read(const esp_partition_t * p, size_t o, void * d, size_t n) { (void)p; (void)o; (void)d; (void)n; return ESP_FAIL; }
static inline esp_err_t esp_partition_write(const esp_partition_t * p, size_t o, const void * d, size_t n) { (void)p; (void)o; (void)d; (void)n; return ESP_FAIL; }
static inline esp_err_t esp_partition_erase_range(const esp_partition_t * p, size_t o, size_t n) { (void)p; (void)o; (void)n; return ESP_FAIL; }
static inline const esp_partition_t * esp_ota_get_running_partition(void) { return 0; }
static inline const esp_partition_t * esp_ota_get_boot_partition(void) { return 0; }
static inline esp_err_t esp_ota_set_boot_partition(const esp_partition_t * p) { (void)p; return ESP_FAIL; }
static inline esp_err_t esp_ota_mark_app_valid_cancel_rollback(void) { return ESP_OK; }
typedef struct { char version[32], project_name[32], time[16], date[16]; } esp_app_desc_t;
static inline esp_err_t esp_ota_get_partition_description(const esp_partition_t * p, esp_app_desc_t * d) { (void)p; (void)d; return ESP_FAIL; }
#define esp_flash_default_chip ((void *)0)
static inline esp_err_t esp_flash_read(void * c, void * b, uint32_t a, uint32_t n) { (void)c; (void)b; (void)a; (void)n; return ESP_FAIL; }
static inline esp_err_t esp_flash_get_size(void * c, uint32_t * s) { (void)c; *s = 0; return ESP_FAIL; }
typedef struct { const char * base_path, * partition_label; size_t max_files; bool format_if_mount_failed; } esp_vfs_spiffs_conf_t;
static inline esp_err_t esp_vfs_spiffs_register(const esp_vfs_spiffs_conf_t * c) { (void)c; return ESP_FAIL; } static inline esp_err_t esp_vfs_spiffs_unregister(const char * l) { (void)l; return ESP_OK; }
static inline esp_err_t esp_intr_free(void * h) { (void)h; return ESP_OK; } static inline bool heap_caps_check_integrity(uint32_t c, bool p) { (void)c; (void)p; return true; }
static inline esp_err_t rtc_gpio_pullup_en(int p) { (void)p; return 0; } static inline esp_err_t esp_sleep_enable_ext0_wakeup(int p, int l) { (void)p; (void)l; return 0; } static inline esp_err_t rtc_gpio_pulldown_dis(int p) { (void)p; return 0; }
typedef int (*vprintf_like_t)(const char *, va_list);
static inline vprintf_like_t esp_log_set_vprintf(vprintf_like_t f) { (void)f; return 0; }
static inline esp_err_t esp_register_freertos_idle_hook_for_cpu(bool (*f)(void), int c) { (void)f; (void)c; return ESP_OK; }
static inline void esp_deregister_freertos_idle_hook_for_cpu(bool (*f)(void), int c) { (void)f; (void)c; }
typedef struct { size_t used_entries, free_entries, total_entries, namespace_count; } nvs_stats_t;
static inline esp_err_t nvs_get_stats(const char * n, nvs_stats_t * s) { (void)n; memset(s, 0, sizeof *s); s->total_entries = 1000; s->free_entries = 1000; return ESP_OK; }
static inline esp_err_t nvs_flash_init(void) { return ESP_OK; }
static inline esp_err_t nvs_flash_erase(void) { return ESP_OK; }
#define ESP_LOGE(...)
#define ESP_LOGW(...)
#define ESP_LOGI(...)
#define ESP_LOGD(...)
// pins: there are none
typedef int gpio_num_t;
enum { GPIO_NUM_NC = -1, GPIO_NUM_0 = 0, GPIO_NUM_39 = 39, GPIO_NUM_MAX = 55 };
typedef int gpio_mode_t, adc1_channel_t, adc2_channel_t, adc_bits_width_t, adc_atten_t, gpio_drive_cap_t, dac_channel_t; typedef void * intr_handle_t; typedef void (*intr_handler_t)(void *);
typedef struct { int x; } sdmmc_card_t; typedef struct { volatile uint32_t size:12, length:12, offset:5, sosf:1, eof:1, owner:1; const uint8_t * buf; struct { void * stqe_next; } qe; } lldesc_t;
static inline esp_err_t gpio_pullup_dis(gpio_num_t p) { (void)p; return 0; } static inline esp_err_t gpio_pulldown_dis(gpio_num_t p) { (void)p; return 0; } static inline int gpio_get_level(gpio_num_t p) { (void)p; return 1; }
static inline esp_err_t gpio_set_drive_capability(gpio_num_t p, int c) { (void)p; (void)c; return 0; }
static inline esp_err_t gpio_reset_pin(gpio_num_t p) { (void)p; return 0; }
static inline esp_err_t gpio_pullup_en(gpio_num_t p) { (void)p; return 0; }
static inline esp_err_t gpio_set_direction(gpio_num_t p, int m) { (void)p; (void)m; return 0; }
static inline esp_err_t gpio_set_level(gpio_num_t p, int m) { (void)p; (void)m; return 0; }
enum { GPIO_MODE_INPUT = 1, GPIO_MODE_OUTPUT = 2, GPIO_MODE_INPUT_OUTPUT = 3 };
#ifdef __cplusplus
}
#endif
