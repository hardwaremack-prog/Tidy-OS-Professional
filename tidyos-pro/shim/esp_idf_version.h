#pragma once
#include <mbedtls/version.h>
#if MBEDTLS_VERSION_MAJOR >= 3
#define ESP_IDF_VERSION_MAJOR 5
#else
#define ESP_IDF_VERSION_MAJOR 4
#define dhcps_offer_t uint8_t
#endif
#define ESP_IDF_VERSION_VAL(a,b,c) (((a)<<16)|((b)<<8)|(c))
#define ESP_IDF_VERSION ESP_IDF_VERSION_VAL(5,5,0)
