#pragma once
#include "WiFi.h"
typedef struct { uint8_t peer_addr[6]; uint8_t lmk[16]; uint8_t channel; int ifidx; bool encrypt; void * priv; } esp_now_peer_info_t; typedef struct { uint8_t * src_addr, * des_addr; struct { int rssi; } * rx_ctrl; } esp_now_recv_info_t; typedef int esp_now_send_status_t; typedef void (*esp_now_recv_cb_t)(const esp_now_recv_info_t *, const uint8_t *, int);
#define ESP_NOW_SEND_SUCCESS 0
#define ESP_NOW_MAX_DATA_LEN 250
inline int esp_now_init() { return ESP_FAIL; } inline int esp_now_deinit() { return 0; } inline int esp_now_add_peer(const esp_now_peer_info_t *) { return ESP_FAIL; } inline int esp_now_mod_peer(const esp_now_peer_info_t *) { return ESP_FAIL; } inline bool esp_now_is_peer_exist(const uint8_t *) { return false; } inline int esp_now_send(const uint8_t *, const uint8_t *, size_t) { return ESP_FAIL; } template <class T> int esp_now_register_recv_cb(T) { return ESP_FAIL; } template <class T> int esp_now_register_send_cb(T) { return ESP_FAIL; }
