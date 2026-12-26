// Tests the production frame decoder with the short packets RubberDeck sends.
#include <unity.h>

#include "../../src/FrameDecoder.h"

static FrameDecoder decoder;

void setUp(void) { frame_decoder_init(&decoder); }
void tearDown(void) {}

void test_mouse_distances_are_never_commands(void) {
  for (int dx = -128; dx <= 127; ++dx) {
    for (int dy = -128; dy <= 127; ++dy) {
      TEST_ASSERT_EQUAL(FD_EVENT_NONE,
                        frame_decoder_feed(&decoder, MOUSE_MOVE_PACKET));
      TEST_ASSERT_EQUAL(FD_EVENT_NONE,
                        frame_decoder_feed(&decoder, static_cast<uint8_t>(dx)));
      TEST_ASSERT_EQUAL(FD_EVENT_MOUSE_MOVE,
                        frame_decoder_feed(&decoder, static_cast<uint8_t>(dy)));
      TEST_ASSERT_EQUAL_INT8(dx, decoder.mouseDx);
      TEST_ASSERT_EQUAL_INT8(dy, decoder.mouseDy);
    }
  }
}

void test_commands_still_work_after_a_mouse_move(void) {
  const uint8_t move[] = {MOUSE_MOVE_PACKET, STX, 0x31};
  for (uint8_t b : move)
    frame_decoder_feed(&decoder, b);

  TEST_ASSERT_EQUAL(FD_EVENT_SINGLE_BYTE, frame_decoder_feed(&decoder, 0x81));
  TEST_ASSERT_EQUAL_HEX8(0x81, decoder.singleByteCmd);

  // 0x80 inside a frame is payload, not a mouse packet.
  const uint8_t frame[] = {STX, VERSION, 7, 0, 1, MOUSE_MOVE_PACKET};
  for (uint8_t b : frame)
    TEST_ASSERT_EQUAL(FD_EVENT_NONE, frame_decoder_feed(&decoder, b));
  TEST_ASSERT_EQUAL(FD_EVENT_FRAME_OK,
                    frame_decoder_feed(&decoder, MOUSE_MOVE_PACKET));
  TEST_ASSERT_EQUAL_UINT8(7, decoder.seqNum);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_mouse_distances_are_never_commands);
  RUN_TEST(test_commands_still_work_after_a_mouse_move);
  return UNITY_END();
}
