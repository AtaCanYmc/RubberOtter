// Compiles the real command executor against the host stubs in test/stubs and
// checks the ACK frames it writes.
#include <stdio.h>
#include <unity.h>

void safety_release_all_hid(); // only declared for ARDUINO builds

#include "../../src/CommandExecutor.cpp"
#include "../../src/MacroStore.cpp"
#include "../../src/Safety.cpp"
#include "../../src/Utils.cpp"

Stream Serial;
Stream *BLE_SERIAL = nullptr;
HostEeprom EEPROM;
HostKeyboard Keyboard;
HostMouse Mouse;

static char g_typed[PAYLOAD_MAX + 1];
static char g_mouse[32];

void safety_release_all_hid() {}
void configureBleName(const char *) {}
void sendHelp() {}
void keyboard_type_text(const char *s) { strcpy(g_typed, s); }
void press_modifier_by_name(const char *, uint16_t) {}
void hold_modifier(const char *) {}
void release_modifier(const char *) {}
void consumer_command(const char *) {}
void mouse_move(int8_t dx, int8_t dy) {
  snprintf(g_mouse, sizeof(g_mouse), "move %d %d", dx, dy);
}
void mouse_click(const char *button) {
  snprintf(g_mouse, sizeof(g_mouse), "click %s", button);
}
void mouse_scroll(int8_t amount) {
  snprintf(g_mouse, sizeof(g_mouse), "scroll %d", amount);
}
void jiggler_set(bool) {}
bool jiggler_get() { return false; }

void setUp(void) {
  memset(&EEPROM, 0, sizeof(EEPROM));
  Keyboard.writes = 0;
  g_typed[0] = '\0';
  g_mouse[0] = '\0';
  safety_init_state(false); // ARMED
}

void tearDown(void) {}

// Runs one command and requires exactly one ACK with the given result code.
static void expect_ack(const char *cmd, uint8_t code) {
  Serial.writtenLen = 0;
  execute_command(cmd, 42);
  const uint8_t ack[] = {
      STX, VERSION, 42, static_cast<uint8_t>(code == 0 ? 1 : 0), code, ETX};
  TEST_ASSERT_EQUAL_UINT_MESSAGE(sizeof(ack), Serial.writtenLen, cmd);
  TEST_ASSERT_EQUAL_HEX8_ARRAY_MESSAGE(ack, Serial.written, sizeof(ack), cmd);
}

void test_macro_run_sends_one_ack_with_the_macro_result(void) {
  expect_ack("macro define m0 { type \"hi\" }", 0);
  expect_ack("macro run m0", 0);
  TEST_ASSERT_EQUAL_STRING("hi", g_typed);

  expect_ack("macro define m1 { bogus }", 0);
  expect_ack("macro run m1", 1);
  expect_ack("macro run m2", 1); // empty slot
  expect_ack("macro run m9", 1);
}

void test_macro_run_inside_a_macro_is_rejected(void) {
  expect_ack("macro define m0 { macro run m0 }", 0);
  expect_ack("macro run m0", 1);
  expect_ack("macro define m1 { enter }", 0);
  expect_ack("macro define m0 { macro run m1 }", 0);
  expect_ack("macro run m0", 1);
  TEST_ASSERT_EQUAL_INT(0, Keyboard.writes);
}

void test_macro_run_is_blocked_when_not_armed(void) {
  expect_ack("macro define m0 { enter }", 0);
  safety_disarm();
  expect_ack("macro run m0", 4);
  TEST_ASSERT_EQUAL_INT(0, Keyboard.writes);
}

void test_macro_define_validates_slot_and_truncates_body(void) {
  expect_ack("macro define m9 { enter }", 1);
  expect_ack("macro define m0 enter", 1);

  char cmd[PAYLOAD_MAX + 1] = "macro define m0 {type \"";
  const size_t start = strlen(cmd);
  memset(cmd + start, 'x', 300);
  strcpy(cmd + start + 300, "\"}");
  expect_ack(cmd, 0);
  char body[PAYLOAD_MAX + 1];
  macro_read(0, body, sizeof(body));
  TEST_ASSERT_EQUAL_UINT(MACRO_SLOT_SIZE - 1, strlen(body));
}

void test_type_stops_at_the_closing_quote(void) {
  expect_ack("type \"a && b; c\"", 0);
  TEST_ASSERT_EQUAL_STRING("a && b; c", g_typed);
  expect_ack("type \"unterminated", 0);
  TEST_ASSERT_EQUAL_STRING("unterminated", g_typed);
}

void test_mouse_command_names(void) {
  expect_ack("mouse click right", 0);
  TEST_ASSERT_EQUAL_STRING("click right", g_mouse);
  expect_ack("mouse scroll -2", 0);
  TEST_ASSERT_EQUAL_STRING("scroll -2", g_mouse);
  expect_ack("mouse right", 1);
  expect_ack("mouse wheel 1", 1);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_macro_run_sends_one_ack_with_the_macro_result);
  RUN_TEST(test_macro_run_inside_a_macro_is_rejected);
  RUN_TEST(test_macro_run_is_blocked_when_not_armed);
  RUN_TEST(test_macro_define_validates_slot_and_truncates_body);
  RUN_TEST(test_type_stops_at_the_closing_quote);
  RUN_TEST(test_mouse_command_names);
  return UNITY_END();
}
