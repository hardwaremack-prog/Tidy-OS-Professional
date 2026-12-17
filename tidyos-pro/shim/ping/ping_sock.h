#pragma once
#include "../WiFi.h"
#include <thread>
#include <atomic>
// Task Manager's "ping the router" line
typedef struct { uint32_t addr; } ip_addr_shim; typedef struct ShimPing * esp_ping_handle_t; typedef void (*esp_ping_cb)(esp_ping_handle_t, void *);
#define ip_addr_t ip_addr_shim
typedef struct { uint32_t count, interval_ms, timeout_ms, data_size; int tos, ttl; ip_addr_shim target_addr; uint32_t task_stack_size, task_prio, interface; } esp_ping_config_t; typedef struct { void * cb_args; esp_ping_cb on_ping_success, on_ping_timeout, on_ping_end; } esp_ping_callbacks_t;
#define ESP_PING_DEFAULT_CONFIG() { 5, 1000, 1000, 64, 0, 64, { 0 }, 4096, 2, 0 }
#define ESP_PING_COUNT_INFINITE 0
#define ESP_PING_PROF_TIMEGAP 1
inline int ipaddr_aton(const char * s, ip_addr_shim * a) { IPAddress i; if (!i.fromString(s)) return 0; a->addr = (uint32_t)i; return 1; }
int linuxPing(uint32_t ip, int timeoutMs);
struct ShimPing { esp_ping_config_t c; esp_ping_callbacks_t k; std::atomic<bool> on{ false }; int ms = 0; };
inline int esp_ping_new_session(const esp_ping_config_t * c, const esp_ping_callbacks_t * k, esp_ping_handle_t * h) { *h = new ShimPing{ *c, *k }; return 0; }
inline int esp_ping_start(esp_ping_handle_t h) { h->on = true; std::thread([h] { while (h->on) { h->ms = linuxPing(h->c.target_addr.addr, h->c.timeout_ms); if (!h->on) break; (h->ms >= 0 ? h->k.on_ping_success : h->k.on_ping_timeout)(h, h->k.cb_args); vTaskDelay(h->c.interval_ms); } }).detach(); return 0; }
inline int esp_ping_stop(esp_ping_handle_t h) { h->on = false; return 0; } inline int esp_ping_delete_session(esp_ping_handle_t h) { h->on = false; return 0; } inline int esp_ping_get_profile(esp_ping_handle_t h, int, void * v, uint32_t) { *(uint32_t *)v = h->ms; return 0; }
