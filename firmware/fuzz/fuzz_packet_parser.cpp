// Fuzz harness for the production RubberOtter v1 FrameDecoder state machine.
// Supports both libFuzzer (`-fsanitize=fuzzer,address,undefined`) and
// standalone deterministic fuzzing (`-DFUZZ_STANDALONE -fsanitize=address,undefined`).

#include "../src/FrameDecoder.h"
#include <cassert>
#include <cstddef>
#include <cstdint>

static void fuzz_one_input(const uint8_t *data, size_t size) {
  FrameDecoder dec;
  frame_decoder_init(&dec);

  for (size_t i = 0; i < size; ++i) {
    FrameDecodeEvent evt = frame_decoder_feed(&dec, data[i]);
    assert(dec.payloadLen <= PAYLOAD_MAX);
    assert(dec.payloadIdx <= PAYLOAD_MAX);
    if (evt == FD_EVENT_FRAME_OK) {
      assert(dec.errorCode == 0);
      assert(dec.payloadBuf[dec.payloadLen] == '\0');
    } else if (evt == FD_EVENT_FRAME_ERR) {
      assert(dec.errorCode >= 1 && dec.errorCode <= 3);
      assert(dec.state == FD_WAIT_STX);
    }
  }

  // Recovery invariant: after draining any in-progress payload (at most
  // PAYLOAD_MAX + 2 bytes) + ETX, a valid frame must decode cleanly.
  for (size_t i = 0; i < PAYLOAD_MAX + 2 && dec.state != FD_WAIT_STX; ++i) {
    (void)frame_decoder_feed(&dec, ETX);
  }
  const uint8_t recovery[] = {STX, VERSION, 0x42, 0x00, 0x02,
                              'o', 'k',     static_cast<uint8_t>('o' ^ 'k'),
                              ETX};
  bool recovered = false;
  for (uint8_t b : recovery) {
    if (frame_decoder_feed(&dec, b) == FD_EVENT_FRAME_OK) {
      assert(dec.seqNum == 0x42);
      assert(dec.payloadLen == 2);
      assert(dec.payloadBuf[0] == 'o' && dec.payloadBuf[1] == 'k');
      recovered = true;
    }
  }
  assert(recovered);
}

#ifdef FUZZ_STANDALONE
#include <cstdio>
#include <vector>

static uint32_t xorshift32(uint32_t &state) {
  uint32_t x = state;
  x ^= x << 13;
  x ^= x >> 17;
  x ^= x << 5;
  state = x;
  return x;
}

int main() {
  uint32_t rng = 0x524F5454u; // "ROTT"
  constexpr size_t kIterations = 50000;
  std::vector<uint8_t> buf;

  for (size_t iter = 0; iter < kIterations; ++iter) {
    size_t len = xorshift32(rng) % 512;
    buf.resize(len);
    for (size_t j = 0; j < len; ++j) {
      uint32_t r = xorshift32(rng);
      if ((r & 0x1F) == 0) {
        buf[j] = STX;
      } else if ((r & 0x1F) == 1) {
        buf[j] = ETX;
      } else if ((r & 0x1F) == 2) {
        buf[j] = VERSION;
      } else {
        buf[j] = static_cast<uint8_t>(r & 0xFF);
      }
    }
    fuzz_one_input(buf.data(), buf.size());
  }

  std::printf("[OK] FrameDecoder standalone fuzzing passed (%zu mutated streams, ASan/UBSan clean).\n",
              kIterations);
  return 0;
}
#else
extern "C" int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  fuzz_one_input(data, size);
  return 0;
}
#endif
