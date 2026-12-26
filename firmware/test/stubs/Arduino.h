#pragma once

// Minimal host stand-in for the Arduino core, enough to compile the command
// executor natively. Bytes written to Serial are captured for assertions.
#include <ctype.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define F(text) (text)
#define HIGH 1
#define LOW 0

class Stream {
public:
  uint8_t written[64];
  size_t writtenLen = 0;

  explicit operator bool() const { return true; }
  size_t write(const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len && writtenLen < sizeof(written); ++i)
      written[writtenLen++] = data[i];
    return len;
  }
  void print(const char *) {}
  void println(const char *) {}
};

extern Stream Serial;

inline void delay(unsigned long) {}
inline unsigned long millis() { return 0; }
inline void digitalWrite(uint8_t, uint8_t) {}
