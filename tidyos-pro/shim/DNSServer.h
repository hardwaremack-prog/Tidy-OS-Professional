#pragma once
#include "WiFi.h"
struct DNSServer { bool start(uint16_t=53,const String& ="*",const IPAddress& =IPAddress()){return false;} void stop(){} void processNextRequest(){} void setErrorReplyCode(int){} void setTTL(uint32_t){} };
enum class DNSReplyCode { NoError=0 };
