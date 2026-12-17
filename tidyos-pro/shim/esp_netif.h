#pragma once
#include "esp_all.h"
typedef struct { int i; } esp_netif_t; typedef struct { struct { int type; union { struct { uint32_t addr; } ip4; } u_addr; } ip; } esp_netif_dns_info_t;
enum { ESP_NETIF_OP_SET, ESP_NETIF_ROUTER_SOLICITATION_ADDRESS, ESP_NETIF_DOMAIN_NAME_SERVER, ESP_NETIF_DNS_MAIN, ESP_IPADDR_TYPE_V4 = 0 };
static inline esp_netif_t * esp_netif_get_handle_from_ifkey(const char * k) { static esp_netif_t n = { 1 }; return strcmp(k, "WIFI_STA_DEF") ? 0 : &n; }
static inline esp_err_t esp_netif_dhcps_stop(esp_netif_t * n) { (void)n; return 0; } static inline esp_err_t esp_netif_dhcps_start(esp_netif_t * n) { (void)n; return 0; } static inline esp_err_t esp_netif_dhcps_option(esp_netif_t * n, int a, int b, void * c, uint32_t d) { (void)n; (void)a; (void)b; (void)c; (void)d; return 0; } static inline esp_err_t esp_netif_set_dns_info(esp_netif_t * n, int a, esp_netif_dns_info_t * d) { (void)n; (void)a; (void)d; return 0; }
static inline int esp_netif_get_netif_impl_index(esp_netif_t * n) { (void)n; return 1; } static inline esp_err_t esp_netif_get_mac(esp_netif_t * n, uint8_t * m) { (void)n; return esp_read_mac(m, ESP_MAC_WIFI_STA); }
