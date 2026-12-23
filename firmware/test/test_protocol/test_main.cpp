#include <ctype.h>
#include <stdint.h>
#include <string.h>
#include <unity.h>

#include "../../src/JigglerCommand.h"
#include "../../src/Keymaps.h"
#include "../../src/Protocol.h"
#include "../../src/Safety.cpp"
#include "../../src/Safety.h"

static uint8_t calc_payload_xor(const uint8_t *data, size_t len) {
  uint8_t x = 0;
  for (size_t i = 0; i < len; ++i)
    x ^= data[i];
  return x;
}

// Host mirror of PacketParser state machine for exhaustive native protocol tests
struct HostFrameResult {
  bool received;
  bool ok;
  uint8_t seq;
  uint8_t code;
  char payload[PAYLOAD_MAX + 1];
};

static HostFrameResult parse_wire_frame(const uint8_t *bytes, size_t len) {
  HostFrameResult res = {false, false, 0, 0, {0}};
  enum State { WAIT_STX, READ_HDR, READ_PAYLOAD, READ_CHECK, WAIT_ETX };
  State st = WAIT_STX;
  uint8_t hdr[4] = {0};
  uint8_t hdrIdx = 0;
  uint16_t payloadLen = 0;
  uint16_t payloadIdx = 0;
  uint8_t seq = 0;
  uint8_t buf[PAYLOAD_MAX + 1] = {0};

  for (size_t i = 0; i < len; ++i) {
    uint8_t b = bytes[i];
    switch (st) {
    case WAIT_STX:
      if (b == STX) {
        hdrIdx = 0;
        payloadLen = 0;
        payloadIdx = 0;
        st = READ_HDR;
      }
      break;
    case READ_HDR:
      hdr[hdrIdx++] = b;
      if (hdrIdx == 4) {
        seq = hdr[1];
        if (hdr[0] != VERSION) {
          res.received = true;
          res.ok = false;
          res.seq = seq;
          res.code = 1;
          st = WAIT_STX;
        } else {
          payloadLen = (static_cast<uint16_t>(hdr[2]) << 8) | hdr[3];
          if (payloadLen > PAYLOAD_MAX) {
            res.received = true;
            res.ok = false;
            res.seq = seq;
            res.code = 2;
            st = WAIT_STX;
          } else {
            payloadIdx = 0;
            st = (payloadLen == 0) ? READ_CHECK : READ_PAYLOAD;
          }
        }
      }
      break;
    case READ_PAYLOAD:
      if (payloadIdx < PAYLOAD_MAX)
        buf[payloadIdx++] = b;
      if (payloadIdx == payloadLen)
        st = READ_CHECK;
      break;
    case READ_CHECK: {
      uint8_t computed = calc_payload_xor(buf, payloadLen);
      res.received = true;
      res.seq = seq;
      if (computed != b) {
        res.ok = false;
        res.code = 3;
        st = WAIT_STX;
      } else {
        buf[payloadLen] = '\0';
        memcpy(res.payload, buf, payloadLen + 1);
        res.ok = true;
        res.code = 0;
        st = WAIT_ETX;
      }
      break;
    }
    case WAIT_ETX:
      if (b == ETX) {
        st = WAIT_STX;
      } else if (b == STX) {
        hdrIdx = 0;
        payloadLen = 0;
        payloadIdx = 0;
        st = READ_HDR;
      } else {
        st = WAIT_STX;
      }
      break;
    }
  }
  return res;
}

static bool host_macro_name_to_slot(const char *name, uint8_t *outSlot) {
  if (!name || !outSlot)
    return false;
  if (name[0] == 'm' && isdigit(static_cast<unsigned char>(name[1])) &&
      name[2] == '\0') {
    int idx = name[1] - '0';
    if (idx >= 0 && idx < 6) {
      *outSlot = static_cast<uint8_t>(idx);
      return true;
    }
  }
  return false;
}

static size_t split_commands(const char *input, char out[][64],
                             size_t max_cmds) {
  size_t count = 0;
  const char *p = input;
  while (*p && count < max_cmds) {
    const char *sep_semi = strchr(p, ';');
    const char *sep_amp = strstr(p, "&&");
    const char *next = nullptr;
    size_t adv = 0;
    if (sep_semi && (!sep_amp || sep_semi < sep_amp)) {
      next = sep_semi;
      adv = 1;
    } else if (sep_amp) {
      next = sep_amp;
      adv = 2;
    }
    size_t len = next ? static_cast<size_t>(next - p) : strlen(p);
    if (len >= 64)
      len = 63;
    memcpy(out[count], p, len);
    out[count][len] = '\0';
    count++;
    if (!next)
      break;
    p = next + adv;
  }
  return count;
}

void test_packet_parser_xor_and_framing(void) {
  const uint8_t payload[] = {'t', 'y', 'p', 'e', ' ', 'o', 'k'};
  uint16_t len = sizeof(payload);
  uint8_t chk = calc_payload_xor(payload, len);
  uint8_t frame[14] = {
      STX, VERSION, 0x02, static_cast<uint8_t>(len >> 8),
      static_cast<uint8_t>(len & 0xFF),
      't', 'y', 'p', 'e', ' ', 'o', 'k', chk, ETX};
  HostFrameResult res = parse_wire_frame(frame, sizeof(frame));
  TEST_ASSERT_TRUE(res.received);
  TEST_ASSERT_TRUE(res.ok);
  TEST_ASSERT_EQUAL_UINT8(0x02, res.seq);
  TEST_ASSERT_EQUAL_UINT8(0, res.code);
  TEST_ASSERT_EQUAL_STRING("type ok", res.payload);
}

void test_packet_parser_rejects_bad_version_oversized_and_bad_xor(void) {
  // Bad version -> code 1
  const uint8_t bad_ver[] = {STX, 0x99, 0x05, 0x00, 0x01, 'a', 'a', ETX};
  HostFrameResult r1 = parse_wire_frame(bad_ver, sizeof(bad_ver));
  TEST_ASSERT_TRUE(r1.received);
  TEST_ASSERT_FALSE(r1.ok);
  TEST_ASSERT_EQUAL_UINT8(1, r1.code);

  // Oversized (> 384) -> code 2
  const uint8_t oversized[] = {STX, VERSION, 0x06, 0x02, 0x00, 0x00, ETX};
  HostFrameResult r2 = parse_wire_frame(oversized, sizeof(oversized));
  TEST_ASSERT_TRUE(r2.received);
  TEST_ASSERT_FALSE(r2.ok);
  TEST_ASSERT_EQUAL_UINT8(2, r2.code);

  // Corrupted XOR -> code 3
  const uint8_t bad_xor[] = {STX, VERSION, 0x07, 0x00, 0x02, 'h', 'i', 0xFF, ETX};
  HostFrameResult r3 = parse_wire_frame(bad_xor, sizeof(bad_xor));
  TEST_ASSERT_TRUE(r3.received);
  TEST_ASSERT_FALSE(r3.ok);
  TEST_ASSERT_EQUAL_UINT8(3, r3.code);
}

void test_packet_parser_recovers_after_corrupt_etx_back_to_back(void) {
  // First frame missing ETX, immediately followed by second valid frame STX
  const uint8_t stream[] = {
      STX, VERSION, 0x01, 0x00, 0x01, 'a', 'a',
      STX, VERSION, 0x02, 0x00, 0x02, 'o', 'k', static_cast<uint8_t>('o' ^ 'k'),
      ETX};
  HostFrameResult r = parse_wire_frame(stream, sizeof(stream));
  TEST_ASSERT_TRUE(r.received);
  TEST_ASSERT_TRUE(r.ok);
  TEST_ASSERT_EQUAL_UINT8(0x02, r.seq);
  TEST_ASSERT_EQUAL_STRING("ok", r.payload);
}

void test_ring_buffer_wraparound_bounds(void) {
  uint16_t head = 0, tail = 0;
  auto ringFree = [&]() -> uint16_t {
    if (head >= tail)
      return RING_BUF_SIZE - (head - tail) - 1;
    return tail - head - 1;
  };
  TEST_ASSERT_EQUAL_UINT16(RING_BUF_SIZE - 1, ringFree());
  for (uint16_t i = 0; i < RING_BUF_SIZE - 1; ++i) {
    head = (head + 1) % RING_BUF_SIZE;
  }
  TEST_ASSERT_EQUAL_UINT16(0, ringFree());
  tail = (tail + 10) % RING_BUF_SIZE;
  TEST_ASSERT_EQUAL_UINT16(10, ringFree());
}

void test_command_executor_chaining(void) {
  char cmds[4][64];
  size_t n = split_commands("type hi&&enter;delay 50", cmds, 4);
  TEST_ASSERT_EQUAL_UINT(3, n);
  TEST_ASSERT_EQUAL_STRING("type hi", cmds[0]);
  TEST_ASSERT_EQUAL_STRING("enter", cmds[1]);
  TEST_ASSERT_EQUAL_STRING("delay 50", cmds[2]);
}

void test_jiggler_actions_change_state(void) {
  bool active = false;
  TEST_ASSERT_TRUE(jiggler_apply_action("start", &active));
  TEST_ASSERT_TRUE(active);
  TEST_ASSERT_TRUE(jiggler_apply_action("stop", &active));
  TEST_ASSERT_FALSE(active);
  TEST_ASSERT_TRUE(jiggler_apply_action("on", &active));
  TEST_ASSERT_TRUE(active);
  TEST_ASSERT_TRUE(jiggler_apply_action("off", &active));
  TEST_ASSERT_FALSE(active);
  TEST_ASSERT_TRUE(jiggler_apply_action("toggle", &active));
  TEST_ASSERT_TRUE(active);
}

void test_jiggler_rejects_unknown_actions(void) {
  const char *const invalid[] = {"", "status", "ON", "started", "on off"};
  for (const char *action : invalid) {
    bool active = true;
    TEST_ASSERT_FALSE(jiggler_apply_action(action, &active));
    TEST_ASSERT_TRUE(active);
    active = false;
    TEST_ASSERT_FALSE(jiggler_apply_action(action, &active));
    TEST_ASSERT_FALSE(active);
  }
}

void test_keymap_translation(void) {
  TEST_ASSERT_EQUAL_CHAR('/', translateKeymapChar('-', KEYMAP_LAYOUT_TR_Q));
  TEST_ASSERT_EQUAL_CHAR('z', translateKeymapChar('y', KEYMAP_LAYOUT_DE));
  TEST_ASSERT_EQUAL_CHAR('@', translateKeymapChar('"', KEYMAP_LAYOUT_UK));
  TEST_ASSERT_EQUAL_CHAR('-', translateKeymapChar('-', KEYMAP_LAYOUT_US));
  TEST_ASSERT_EQUAL_CHAR('A', translateKeymapChar('A', KEYMAP_LAYOUT_TR_Q));
}

void test_macro_slot_validation(void) {
  uint8_t slot = 99;
  TEST_ASSERT_TRUE(host_macro_name_to_slot("m0", &slot));
  TEST_ASSERT_EQUAL_UINT8(0, slot);
  TEST_ASSERT_TRUE(host_macro_name_to_slot("m5", &slot));
  TEST_ASSERT_EQUAL_UINT8(5, slot);
  TEST_ASSERT_FALSE(host_macro_name_to_slot("m6", &slot));
  TEST_ASSERT_FALSE(host_macro_name_to_slot("x0", &slot));
  TEST_ASSERT_FALSE(host_macro_name_to_slot("", &slot));
  TEST_ASSERT_FALSE(host_macro_name_to_slot(nullptr, &slot));
}

void test_safety_default_passive_and_arm(void) {
  safety_init_state(true);
  TEST_ASSERT_EQUAL_UINT8(SAFETY_PASSIVE, safety_get_state());
  TEST_ASSERT_FALSE(safety_is_armed());
  TEST_ASSERT_FALSE(safety_is_estopped());
  TEST_ASSERT_EQUAL_STRING("PASSIVE", safety_state_name());

  TEST_ASSERT_TRUE(safety_arm());
  TEST_ASSERT_TRUE(safety_is_armed());
  TEST_ASSERT_EQUAL_STRING("ARMED", safety_state_name());
}

void test_safety_non_safe_boot_and_disarm(void) {
  safety_init_state(false);
  TEST_ASSERT_TRUE(safety_is_armed());
  safety_disarm();
  TEST_ASSERT_EQUAL_UINT8(SAFETY_PASSIVE, safety_get_state());
  TEST_ASSERT_FALSE(safety_is_armed());
}

void test_safety_estop_blocks_rearm_until_cleared(void) {
  safety_init_state(false);
  TEST_ASSERT_TRUE(safety_is_armed());

  safety_trigger_estop();
  TEST_ASSERT_TRUE(safety_is_estopped());
  TEST_ASSERT_FALSE(safety_is_armed());
  TEST_ASSERT_EQUAL_STRING("ESTOPPED", safety_state_name());

  TEST_ASSERT_FALSE(safety_arm());
  TEST_ASSERT_TRUE(safety_is_estopped());

  safety_clear_estop();
  TEST_ASSERT_EQUAL_UINT8(SAFETY_PASSIVE, safety_get_state());
  TEST_ASSERT_FALSE(safety_is_armed());
  TEST_ASSERT_TRUE(safety_arm());
  TEST_ASSERT_TRUE(safety_is_armed());
}

void test_safety_disconnect_resets_to_passive(void) {
  safety_init_state(true);
  TEST_ASSERT_TRUE(safety_arm());
  TEST_ASSERT_TRUE(safety_is_armed());

  safety_reset_to_passive();
  TEST_ASSERT_EQUAL_UINT8(SAFETY_PASSIVE, safety_get_state());
  TEST_ASSERT_FALSE(safety_is_armed());
}

void test_packet_parser_exact_max_384_and_zero_len_payload(void) {
  // Zero-length payload (READ_HDR -> READ_CHECK directly)
  const uint8_t zero_frame[] = {STX, VERSION, 0x10, 0x00, 0x00, 0x00, ETX};
  HostFrameResult r0 = parse_wire_frame(zero_frame, sizeof(zero_frame));
  TEST_ASSERT_TRUE(r0.received);
  TEST_ASSERT_TRUE(r0.ok);
  TEST_ASSERT_EQUAL_UINT8(0x10, r0.seq);
  TEST_ASSERT_EQUAL_STRING("", r0.payload);

  // Exact PAYLOAD_MAX (384 bytes -> big-endian 0x01, 0x80)
  uint8_t max_frame[7 + PAYLOAD_MAX];
  max_frame[0] = STX;
  max_frame[1] = VERSION;
  max_frame[2] = 0x11;
  max_frame[3] = static_cast<uint8_t>(PAYLOAD_MAX >> 8);
  max_frame[4] = static_cast<uint8_t>(PAYLOAD_MAX & 0xFF);
  memset(max_frame + 5, 'Z', PAYLOAD_MAX);
  max_frame[5 + PAYLOAD_MAX] = 0; // 384 is even -> XOR of 'Z' * 384 == 0
  max_frame[6 + PAYLOAD_MAX] = ETX;

  HostFrameResult rmax = parse_wire_frame(max_frame, sizeof(max_frame));
  TEST_ASSERT_TRUE(rmax.received);
  TEST_ASSERT_TRUE(rmax.ok);
  TEST_ASSERT_EQUAL_UINT8(0x11, rmax.seq);
  TEST_ASSERT_EQUAL_UINT(PAYLOAD_MAX, strlen(rmax.payload));
}

void test_packet_parser_embedded_stx_etx_and_leading_noise(void) {
  const uint8_t payload[] = {STX, 'X', ETX};
  uint8_t chk = calc_payload_xor(payload, sizeof(payload));
  const uint8_t stream[] = {0x99, 0xAA, 0x00, STX, VERSION, 0x22,
                            0x00, 0x03, STX,  'X', ETX,     chk,  ETX};
  HostFrameResult r = parse_wire_frame(stream, sizeof(stream));
  TEST_ASSERT_TRUE(r.received);
  TEST_ASSERT_TRUE(r.ok);
  TEST_ASSERT_EQUAL_UINT8(0x22, r.seq);
  TEST_ASSERT_EQUAL_UINT8(STX, static_cast<uint8_t>(r.payload[0]));
  TEST_ASSERT_EQUAL_CHAR('X', r.payload[1]);
  TEST_ASSERT_EQUAL_UINT8(ETX, static_cast<uint8_t>(r.payload[2]));
}

void test_safety_estop_latch_resists_disarm_and_reset_to_passive(void) {
  safety_init_state(false);
  safety_trigger_estop();
  safety_disarm();
  TEST_ASSERT_TRUE(safety_is_estopped());
  safety_reset_to_passive();
  TEST_ASSERT_TRUE(safety_is_estopped());
}

void test_safety_clear_estop_does_not_disarm_armed_state(void) {
  safety_init_state(false);
  TEST_ASSERT_TRUE(safety_is_armed());
  safety_clear_estop();
  TEST_ASSERT_TRUE(safety_is_armed());
}

void test_safety_require_physical_confirm_blocks_software_arm_and_reset(void) {
  safety_init_state(true);
  safety_set_require_physical_confirm(true);
  TEST_ASSERT_TRUE(safety_requires_physical_confirm());
  TEST_ASSERT_EQUAL_STRING("PHYS_ONLY", safety_policy_name());

  // Software arm must be rejected; physical Pin 3 arm succeeds
  TEST_ASSERT_FALSE(safety_arm());
  TEST_ASSERT_FALSE(safety_arm_with_origin(SAFETY_ORIGIN_SOFTWARE));
  TEST_ASSERT_FALSE(safety_is_armed());
  TEST_ASSERT_TRUE(safety_arm_with_origin(SAFETY_ORIGIN_PHYSICAL));
  TEST_ASSERT_TRUE(safety_is_armed());

  // Software estop latches ESTOPPED; software reset must be rejected under PHYS_ONLY
  safety_trigger_estop_with_origin(SAFETY_ORIGIN_SOFTWARE);
  TEST_ASSERT_TRUE(safety_is_estopped());
  TEST_ASSERT_FALSE(safety_clear_estop_with_origin(SAFETY_ORIGIN_SOFTWARE));
  TEST_ASSERT_TRUE(safety_is_estopped());

  // Physical Pin 3 press clears ESTOPPED -> PASSIVE
  TEST_ASSERT_TRUE(safety_clear_estop_with_origin(SAFETY_ORIGIN_PHYSICAL));
  TEST_ASSERT_EQUAL_UINT8(SAFETY_PASSIVE, safety_get_state());
}

void test_safety_physical_estop_resists_software_reset_and_downgrade(void) {
  safety_init_state(false);
  TEST_ASSERT_FALSE(safety_requires_physical_confirm());
  TEST_ASSERT_EQUAL_STRING("SOFT_OR_PHYS", safety_policy_name());

  // Physical Pin 4 E-Stop sets sticky physical latch
  safety_trigger_estop_with_origin(SAFETY_ORIGIN_PHYSICAL);
  TEST_ASSERT_TRUE(safety_is_estopped());
  TEST_ASSERT_TRUE(safety_is_physical_estop_latched());

  // Subsequent software estop must NOT downgrade physical latch
  safety_trigger_estop_with_origin(SAFETY_ORIGIN_SOFTWARE);
  TEST_ASSERT_TRUE(safety_is_physical_estop_latched());

  // Software reset must fail even when REQUIRE_PHYSICAL_CONFIRM=0
  TEST_ASSERT_FALSE(safety_clear_estop_with_origin(SAFETY_ORIGIN_SOFTWARE));
  TEST_ASSERT_TRUE(safety_is_estopped());

  // Physical Pin 3 clear succeeds and resets physical latch
  TEST_ASSERT_TRUE(safety_clear_estop_with_origin(SAFETY_ORIGIN_PHYSICAL));
  TEST_ASSERT_EQUAL_UINT8(SAFETY_PASSIVE, safety_get_state());
  TEST_ASSERT_FALSE(safety_is_physical_estop_latched());
}

void test_keymap_control_and_special_chars(void) {
  TEST_ASSERT_EQUAL_CHAR('\0', translateKeymapChar('\0', KEYMAP_LAYOUT_TR_Q));
  TEST_ASSERT_EQUAL_CHAR('\n', translateKeymapChar('\n', KEYMAP_LAYOUT_DE));
  TEST_ASSERT_EQUAL_CHAR('\t', translateKeymapChar('\t', KEYMAP_LAYOUT_UK));
  TEST_ASSERT_EQUAL_CHAR('z', translateKeymapChar('y', KEYMAP_LAYOUT_DE));
  TEST_ASSERT_EQUAL_CHAR('y', translateKeymapChar('z', KEYMAP_LAYOUT_DE));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_packet_parser_xor_and_framing);
  RUN_TEST(test_packet_parser_rejects_bad_version_oversized_and_bad_xor);
  RUN_TEST(test_packet_parser_recovers_after_corrupt_etx_back_to_back);
  RUN_TEST(test_packet_parser_exact_max_384_and_zero_len_payload);
  RUN_TEST(test_packet_parser_embedded_stx_etx_and_leading_noise);
  RUN_TEST(test_ring_buffer_wraparound_bounds);
  RUN_TEST(test_command_executor_chaining);
  RUN_TEST(test_jiggler_actions_change_state);
  RUN_TEST(test_jiggler_rejects_unknown_actions);
  RUN_TEST(test_keymap_translation);
  RUN_TEST(test_keymap_control_and_special_chars);
  RUN_TEST(test_macro_slot_validation);
  RUN_TEST(test_safety_default_passive_and_arm);
  RUN_TEST(test_safety_non_safe_boot_and_disarm);
  RUN_TEST(test_safety_estop_blocks_rearm_until_cleared);
  RUN_TEST(test_safety_disconnect_resets_to_passive);
  RUN_TEST(test_safety_estop_latch_resists_disarm_and_reset_to_passive);
  RUN_TEST(test_safety_clear_estop_does_not_disarm_armed_state);
  RUN_TEST(test_safety_require_physical_confirm_blocks_software_arm_and_reset);
  RUN_TEST(test_safety_physical_estop_resists_software_reset_and_downgrade);
  return UNITY_END();
}
