/*
  RubberOtter.ino
  Main Arduino sketch for Rubber Otter firmware project.
*/

#include "CommandExecutor.h"
#include "Hardware.h"
#include "InputHelpers.h"
#include "MacroStore.h"
#include "PacketParser.h"
#include "Safety.h"
#include <Arduino.h>

void setup() {
  Serial.begin(115200);
  initHardware();
  macro_store_init();
  initPacketParser();
  initCommandExecutor();
  safety_init();

  Serial.println(F("Rubber Otter ready"));
  if (BLE_SERIAL) BLE_SERIAL->println(F("Rubber Otter ready"));
  delay(500);
}

void loop() {
  static bool serialWasConnected = false;
  bool serialConnected = static_cast<bool>(Serial);
  if (serialWasConnected && !serialConnected) {
    safety_reset_to_passive();
    safety_release_all_hid();
  }
  serialWasConnected = serialConnected;

  safety_poll();
  packetParser_poll();
  jiggler_poll();
  delay(1);
}
