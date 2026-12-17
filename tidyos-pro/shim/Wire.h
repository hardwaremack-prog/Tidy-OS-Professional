#pragma once
#include "Arduino.h"
struct TwoWire : Stream { TwoWire(int=0){} bool begin(int=-1,int=-1,uint32_t=0){return false;} void end(){} void setClock(uint32_t){} void setTimeOut(int){} void beginTransmission(int){} uint8_t endTransmission(bool=true){return 2;} uint8_t requestFrom(int,int){return 0;} using Print::write; size_t write(const uint8_t*,size_t n) override {return n;} size_t write(int){return 1;} int available() override {return 0;} int read() override {return -1;} }; extern TwoWire Wire, Wire1;
