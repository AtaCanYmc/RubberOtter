#pragma once

#include "Protocol.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Host-testable, zero-Arduino-dependency RubberOtter v1 frame decoder.
// Shared by firmware/src/PacketParser.cpp, native Unity tests, and
// firmware/fuzz/fuzz_packet_parser.cpp.
enum FrameDecodeState : uint8_t {
  FD_WAIT_STX = 0,
  FD_READ_HDR = 1,
  FD_READ_PAYLOAD = 2,
  FD_READ_CHECK = 3,
  FD_WAIT_ETX = 4,
  FD_READ_MOUSE_DX = 5,
  FD_READ_MOUSE_DY = 6,
};

enum FrameDecodeEvent : uint8_t {
  FD_EVENT_NONE = 0,
  FD_EVENT_SINGLE_BYTE = 1,
  FD_EVENT_FRAME_OK = 2,
  FD_EVENT_FRAME_ERR = 3,
  FD_EVENT_MOUSE_MOVE = 4,
};

struct FrameDecoder {
  FrameDecodeState state;
  uint8_t headerBuf[4];
  uint8_t hdrIdx;
  uint16_t payloadLen;
  uint16_t payloadIdx;
  uint8_t seqNum;
  uint8_t errorCode;
  uint8_t singleByteCmd;
  int8_t mouseDx;
  int8_t mouseDy;
  uint8_t payloadBuf[PAYLOAD_MAX + 1];
};

inline void frame_decoder_init(FrameDecoder *d) {
  d->state = FD_WAIT_STX;
  d->hdrIdx = 0;
  d->payloadLen = 0;
  d->payloadIdx = 0;
  d->seqNum = 0;
  d->errorCode = 0;
  d->singleByteCmd = 0;
  d->mouseDx = 0;
  d->mouseDy = 0;
  d->payloadBuf[0] = '\0';
}

inline FrameDecodeEvent frame_decoder_feed(FrameDecoder *d, uint8_t b) {
  switch (d->state) {
  case FD_WAIT_STX:
    if (b == STX) {
      d->hdrIdx = 0;
      d->payloadLen = 0;
      d->payloadIdx = 0;
      d->state = FD_READ_HDR;
    } else if (b == MOUSE_MOVE_PACKET) {
      // The next two bytes are distances, never commands.
      d->state = FD_READ_MOUSE_DX;
    } else if (b >= 0x10 && b <= 0x8F) {
      d->singleByteCmd = b;
      return FD_EVENT_SINGLE_BYTE;
    }
    break;

  case FD_READ_MOUSE_DX:
    d->mouseDx = static_cast<int8_t>(b);
    d->state = FD_READ_MOUSE_DY;
    break;

  case FD_READ_MOUSE_DY:
    d->mouseDy = static_cast<int8_t>(b);
    d->state = FD_WAIT_STX;
    return FD_EVENT_MOUSE_MOVE;

  case FD_READ_HDR:
    d->headerBuf[d->hdrIdx++] = b;
    if (d->hdrIdx == 4) {
      d->seqNum = d->headerBuf[1];
      if (d->headerBuf[0] != VERSION) {
        d->errorCode = 1;
        d->state = FD_WAIT_STX;
        return FD_EVENT_FRAME_ERR;
      }
      d->payloadLen =
          (static_cast<uint16_t>(d->headerBuf[2]) << 8) | d->headerBuf[3];
      if (d->payloadLen > PAYLOAD_MAX) {
        d->payloadLen = 0;
        d->errorCode = 2;
        d->state = FD_WAIT_STX;
        return FD_EVENT_FRAME_ERR;
      }
      d->payloadIdx = 0;
      d->state = (d->payloadLen == 0) ? FD_READ_CHECK : FD_READ_PAYLOAD;
    }
    break;

  case FD_READ_PAYLOAD:
    if (d->payloadIdx < PAYLOAD_MAX) {
      d->payloadBuf[d->payloadIdx++] = b;
    }
    if (d->payloadIdx == d->payloadLen) {
      d->state = FD_READ_CHECK;
    }
    break;

  case FD_READ_CHECK: {
    uint8_t computed = 0;
    for (uint16_t i = 0; i < d->payloadLen; ++i) {
      computed ^= d->payloadBuf[i];
    }
    if (computed != b) {
      d->errorCode = 3;
      d->state = FD_WAIT_STX;
      return FD_EVENT_FRAME_ERR;
    }
    d->payloadBuf[d->payloadLen] = '\0';
    d->errorCode = 0;
    d->state = FD_WAIT_ETX;
    return FD_EVENT_FRAME_OK;
  }

  case FD_WAIT_ETX:
    if (b == ETX) {
      d->state = FD_WAIT_STX;
    } else if (b == STX) {
      d->hdrIdx = 0;
      d->payloadLen = 0;
      d->payloadIdx = 0;
      d->state = FD_READ_HDR;
    } else {
      // Reset to FD_WAIT_STX on corrupt ETX to prevent parser lockup
      d->state = FD_WAIT_STX;
    }
    break;
  }
  return FD_EVENT_NONE;
}
