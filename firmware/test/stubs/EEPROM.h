#pragma once

#include <stdint.h>

struct HostEeprom {
  uint8_t cells[2048];
  uint8_t read(int addr) const { return cells[addr]; }
  void write(int addr, uint8_t value) { cells[addr] = value; }
  void update(int addr, uint8_t value) { cells[addr] = value; }
};

extern HostEeprom EEPROM;
