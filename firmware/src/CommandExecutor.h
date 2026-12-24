#pragma once

#include <Arduino.h>

void initCommandExecutor();

// Runs a command or a chain joined by && or ; and sends one ACK with the
// result. The payload is modified while parsing, so do not pass a string
// literal.
void execute_command(char *payload, uint8_t seq);
