// "Wi-Fi" = whatever network the Pi is on. Joining networks and hotspots stay the Pi's own job.
#pragma once
#include "Arduino.h"
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
typedef enum { WL_NO_SHIELD = 255, WL_IDLE_STATUS = 0, WL_NO_SSID_AVAIL, WL_SCAN_COMPLETED, WL_CONNECTED, WL_CONNECT_FAILED, WL_CONNECTION_LOST, WL_DISCONNECTED } wl_status_t;
typedef enum { WIFI_MODE_NULL, WIFI_MODE_STA, WIFI_MODE_AP, WIFI_MODE_APSTA } wifi_mode_t;
#define WIFI_OFF WIFI_MODE_NULL
#define WIFI_STA WIFI_MODE_STA
#define WIFI_AP WIFI_MODE_AP
#define WIFI_AP_STA WIFI_MODE_APSTA
typedef enum { WIFI_PS_NONE, WIFI_PS_MIN_MODEM, WIFI_PS_MAX_MODEM } wifi_ps_type_t; typedef int wifi_power_t;
enum { WIFI_POWER_19_5dBm = 78, WIFI_POWER_15dBm = 60, WIFI_POWER_11dBm = 44, WIFI_POWER_8_5dBm = 34, WIFI_POWER_17dBm = 68, WIFI_POWER_13dBm = 52 };
typedef enum { WIFI_AUTH_OPEN, WIFI_AUTH_WEP, WIFI_AUTH_WPA_PSK, WIFI_AUTH_WPA2_PSK, WIFI_AUTH_WPA_WPA2_PSK, WIFI_AUTH_WPA2_ENTERPRISE, WIFI_AUTH_WPA3_PSK, WIFI_AUTH_WPA2_WPA3_PSK } wifi_auth_mode_t;
typedef enum { ARDUINO_EVENT_WIFI_READY, ARDUINO_EVENT_WIFI_STA_DISCONNECTED, ARDUINO_EVENT_WIFI_STA_GOT_IP, ARDUINO_EVENT_WIFI_STA_CONNECTED, ARDUINO_EVENT_WIFI_AP_STACONNECTED, ARDUINO_EVENT_WIFI_AP_STADISCONNECTED, ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED, ARDUINO_EVENT_MAX } arduino_event_id_t;
typedef arduino_event_id_t WiFiEvent_t; typedef struct { uint32_t addr; } esp_ip4_addr_t; typedef struct { struct { uint8_t ssid[32]; int reason, rssi; } wifi_sta_disconnected; struct { struct { esp_ip4_addr_t ip; } ip_info; } got_ip; struct { esp_ip4_addr_t ip; } wifi_ap_staipassigned; struct { uint8_t mac[6]; int aid; } wifi_ap_staconnected, wifi_ap_stadisconnected; } arduino_event_info_t; typedef arduino_event_info_t WiFiEventInfo_t;
#define WIFI_SCAN_RUNNING (-1)
#define WIFI_SCAN_FAILED (-2)
class Client : public Stream {};
class WiFiClient : public Client {
protected: struct Sock; std::shared_ptr<Sock> s;
public:
  WiFiClient() {} explicit WiFiClient(int fd); using Print::write;
  int connect(const char *, uint16_t, int32_t ms = 5000); int connect(IPAddress, uint16_t, int32_t ms = 5000); size_t write(const uint8_t *, size_t) override; int available() override; int read() override; int read(uint8_t *, size_t); int peek() override;
  void flush() override {} void stop(); uint8_t connected(); operator bool() { return connected(); } int fd() const; void setNoDelay(bool); void setTimeout(uint32_t sec) { to = sec < 100 ? sec * 1000 : sec; } IPAddress remoteIP() const; uint16_t remotePort() const; IPAddress localIP() const;
  int setSocketOption(int, char *, size_t) { return 0; } int setOption(int, int *) { return 0; }
};
class WiFiServer { int fd = -1; uint16_t port; int nextFd = -1; public: WiFiServer(uint16_t p = 80, uint8_t = 4) : port(p) {} void begin(uint16_t p = 0); void end(); void stop() { end(); } void close() { end(); } WiFiClient available(); WiFiClient accept() { return available(); } bool hasClient(); void setNoDelay(bool) {} operator bool() { return fd >= 0; } };
typedef std::function<void(WiFiEvent_t, WiFiEventInfo_t)> WiFiEventFuncCb;
struct WiFiClass {
  wl_status_t status(); IPAddress localIP(); IPAddress gatewayIP(); IPAddress subnetMask(); IPAddress broadcastIP(); IPAddress dnsIP(int = 0); String macAddress(); uint8_t * macAddress(uint8_t *); String SSID(); int32_t RSSI(); int32_t channel() { return 0; }
  String SSID(uint8_t) { return ""; } int32_t RSSI(uint8_t) { return 0; } int32_t channel(uint8_t) { return 0; } wifi_auth_mode_t encryptionType(uint8_t) { return WIFI_AUTH_OPEN; } uint8_t * BSSID(uint8_t = 0) { static uint8_t z[6]; return z; } String BSSIDstr(uint8_t = 0) { return ""; }
  int begin(const char * = nullptr, const char * = nullptr, int = 0, const uint8_t * = nullptr, bool = true) { return status(); } bool disconnect(bool = false, bool = false) { return true; } bool mode(wifi_mode_t) { return true; } wifi_mode_t getMode() { return WIFI_MODE_STA; } bool setAutoReconnect(bool) { return true; } bool reconnect() { return true; } void persistent(bool) {} bool setSleep(bool) { return true; } bool setSleep(wifi_ps_type_t) { return true; } bool setTxPower(wifi_power_t) { return true; } bool setHostname(const char *) { return true; } const char * getHostname();
  int16_t scanNetworks(bool = false, bool = false, bool = false, uint32_t = 300, uint8_t = 0) { return 0; } int16_t scanComplete() { return 0; } void scanDelete() {}
  bool softAP(const char *, const char * = nullptr, int = 1, int = 0, int = 4) { return false; } bool softAPConfig(IPAddress, IPAddress, IPAddress, IPAddress = IPAddress(), IPAddress = IPAddress()) { return true; } bool softAPdisconnect(bool = false) { return true; } IPAddress softAPIP() { return IPAddress(); } int softAPgetStationNum() { return 0; } String softAPSSID() { return ""; }
  int hostByName(const char *, IPAddress &); int onEvent(WiFiEventFuncCb, arduino_event_id_t = ARDUINO_EVENT_MAX) { return 0; } bool config(IPAddress, IPAddress, IPAddress, IPAddress = IPAddress(), IPAddress = IPAddress()) { return true; } bool isConnected() { return status() == WL_CONNECTED; }
};
extern WiFiClass WiFi;
typedef struct { uint8_t ssid[32], password[64]; uint8_t ssid_len; int channel, authmode; uint8_t max_connection; uint16_t beacon_interval; struct { int capable, required; } pmf_cfg; int pairwise_cipher; } wifi_ap_config_t;
typedef union { wifi_ap_config_t ap; struct { uint8_t ssid[32], password[64]; } sta; } wifi_config_t;
enum { WIFI_IF_STA, WIFI_IF_AP }; typedef int wifi_interface_t; typedef int wifi_second_chan_t;
inline esp_err_t esp_wifi_get_mode(wifi_mode_t * m) { *m = WIFI_MODE_STA; return ESP_OK; } inline esp_err_t esp_wifi_get_channel(uint8_t * c, wifi_second_chan_t *) { *c = 0; return ESP_FAIL; } inline esp_err_t esp_wifi_get_config(int, wifi_config_t *) { return ESP_FAIL; } inline esp_err_t esp_wifi_set_config(int, wifi_config_t *) { return ESP_FAIL; } inline esp_err_t esp_wifi_deauth_sta(int) { return ESP_OK; } inline esp_err_t esp_wifi_get_max_tx_power(int8_t * p) { *p = 0; return ESP_FAIL; }
#include "esp_netif.h"
#include "WiFiUdp.h"
