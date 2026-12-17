#pragma once
#include "Arduino.h"
struct SPIClass { SPIClass(int=0){} void begin(int=0,int=0,int=0,int=0){} void end(){} }; extern SPIClass SPI;
