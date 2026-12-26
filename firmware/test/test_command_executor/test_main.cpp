// Compiles the real command executor against the host stubs in test/stubs and
// checks the ACK frames it writes.
#include <stdio.h>
#include <unity.h>

// Only declared for ARDUINO builds
void safety_release_all_hid();
void safety_poll();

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
static char g_name[PAYLOAD_MAX + 1];
static KeyCombo g_pressed;
static int g_presses;
static uint8_t g_held;
static int g_pollsUntilEstop; // 0 = the E-stop pin is never pressed

void safety_release_all_hid() {}
void safety_poll() {
  if (g_pollsUntilEstop && --g_pollsUntilEstop == 0)
    safety_trigger_estop_with_origin(SAFETY_ORIGIN_PHYSICAL);
}
void configureBleName(const char *name) { strcpy(g_name, name); }
void sendHelp() {}
void keyboard_type_text(const char *s) { strcat(g_typed, s); }
void press_keys(const KeyCombo &combo) {
  g_pressed = combo;
  ++g_presses;
}
void hold_modifiers(uint8_t mods) { g_held |= mods; }
void release_modifiers(uint8_t mods) { g_held &= ~mods; }
void release_all_keys() { g_held = 0; }
bool consumer_command(const char *cmd) { return strcmp(cmd, "mute") == 0; }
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
  g_presses = 0;
  g_held = 0;
  g_pollsUntilEstop = 0;
  safety_init_state(false); // ARMED
}

void tearDown(void) {}

// Runs one command and requires exactly one ACK with the given result code.
static void expect_ack(const char *cmd, uint8_t code) {
  char payload[PAYLOAD_MAX + 1];
  strcpy(payload, cmd);
  Serial.writtenLen = 0;
  g_typed[0] = '\0';
  execute_command(payload, 42);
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

void test_type_keeps_escaped_quotes(void) {
  expect_ack("type \"say \\\"hi\\\"\"", 0);
  TEST_ASSERT_EQUAL_STRING("say \\\"hi\\\"", g_typed);
}

void test_chain_runs_every_step_with_one_ack(void) {
  expect_ack("type \"b\" && delay 1;type \"4\"&&enter", 0);
  TEST_ASSERT_EQUAL_STRING("b4", g_typed);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes);
}

void test_chain_separators_inside_quotes_are_text(void) {
  expect_ack("type \"a && b; \\\" && enter\" && tab", 0);
  TEST_ASSERT_EQUAL_STRING("a && b; \\\" && enter", g_typed);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes);

  // An escaped backslash does not escape the closing quote.
  expect_ack("type \"a\\\\\" && enter", 0);
  TEST_ASSERT_EQUAL_STRING("a\\\\", g_typed);
  TEST_ASSERT_EQUAL_INT(2, Keyboard.writes);
}

void test_chain_stops_at_the_first_failure(void) {
  expect_ack("enter && bogus && enter", 1);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes);
  expect_ack("enter &&", 1); // empty step
  expect_ack(";enter", 1);
  TEST_ASSERT_EQUAL_INT(2, Keyboard.writes);
}

void test_chain_checks_safety_before_every_step(void) {
  expect_ack("enter && safety disarm && enter", 4);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes);
  expect_ack("safety status && enter", 4);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes);

  safety_init_state(false);
  g_pollsUntilEstop = 2; // pressed after the first step
  expect_ack("enter && enter && enter", 4);
  TEST_ASSERT_EQUAL_INT(2, Keyboard.writes);
  TEST_ASSERT_TRUE(safety_is_estopped());
}

void test_macros_store_and_run_chains(void) {
  expect_ack("macro define m0 { type \"}\" && enter } && tab", 0);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes); // only tab ran
  expect_ack("macro run m0 && type \"!\"", 0);
  TEST_ASSERT_EQUAL_STRING("}!", g_typed);
  TEST_ASSERT_EQUAL_INT(2, Keyboard.writes);

  expect_ack("macro define m1 { enter; bogus; enter }", 0);
  expect_ack("macro run m1 && enter", 1);
  TEST_ASSERT_EQUAL_INT(3, Keyboard.writes);
}

void test_ble_name_is_parsed_and_capped(void) {
  expect_ack("ble name \"Otter Pro\" && enter", 0);
  TEST_ASSERT_EQUAL_STRING("Otter Pro", g_name);
  TEST_ASSERT_EQUAL_INT(1, Keyboard.writes);
  expect_ack("ble name \"\"", 1);
  expect_ack("ble name Otter", 1);

  char cmd[PAYLOAD_MAX + 1] = "ble name \"";
  const size_t start = strlen(cmd);
  memset(cmd + start, 'n', 80);
  strcpy(cmd + start + 80, "\"");
  expect_ack(cmd, 0);
  TEST_ASSERT_EQUAL_UINT(63, strlen(g_name));
}

void test_mouse_command_names(void) {
  expect_ack("mouse click right", 0);
  TEST_ASSERT_EQUAL_STRING("click right", g_mouse);
  expect_ack("mouse scroll -2", 0);
  TEST_ASSERT_EQUAL_STRING("scroll -2", g_mouse);
  expect_ack("mouse right", 1);
  expect_ack("mouse wheel 1", 1);
}

static void expect_press(const char *cmd, uint8_t mods, uint8_t key,
                         uint16_t ms = 50) {
  g_presses = 0;
  expect_ack(cmd, 0);
  TEST_ASSERT_EQUAL_INT_MESSAGE(1, g_presses, cmd);
  TEST_ASSERT_EQUAL_HEX8_MESSAGE(mods, g_pressed.mods, cmd);
  TEST_ASSERT_EQUAL_UINT8_MESSAGE(key, g_pressed.key, cmd);
  TEST_ASSERT_EQUAL_UINT16_MESSAGE(ms, g_pressed.ms, cmd);
}

void test_press_runs_key_combinations(void) {
  expect_press("press GUI space", KEYMOD_GUI, ' ');
  expect_press("press CTRL C", KEYMOD_CTRL, 'c');
  expect_press("press ctrl+c", KEYMOD_CTRL, 'c');
  expect_press("press alt + tab", KEYMOD_ALT, SK_TAB);
  expect_press("press ctrl+shift+esc", KEYMOD_CTRL | KEYMOD_SHIFT, SK_ESC);
  expect_press("press cmd+plus", KEYMOD_GUI, '+');
  expect_press("press ctrl+semicolon", KEYMOD_CTRL, ';');
  expect_press("press f1", 0, SK_F1);
  expect_press("press f5", 0, SK_F1 + 4);
  expect_press("press alt+F12 120", KEYMOD_ALT, SK_F1 + 11, 120);
  expect_press("press right", 0, SK_RIGHT);
}

void test_press_separates_digit_keys_from_hold_time(void) {
  expect_press("press shift 50", KEYMOD_SHIFT, 0, 50);
  expect_press("press gui 5", KEYMOD_GUI, 0, 5);
  expect_press("press gui+5", KEYMOD_GUI, '5');
  expect_press("press gui+5 200", KEYMOD_GUI, '5', 200);
  expect_press("press 5", 0, '5');
}

void test_press_rejects_what_it_cannot_do(void) {
  const char *bad[] = {"press ",         "press bogus",       "press ctrl+bogus",
                       "press ctrl+",    "press +c",          "press ctrl++c",
                       "press a b",      "press ctrl 50 c",   "press ctrl 50+c",
                       "press f0",       "press f13",         "press f1x",
                       "press gui 40000", "press gui 9999999", "press gui -5",
                       "press VOLUME_UP"};
  for (const char *cmd : bad)
    expect_ack(cmd, 1);
  TEST_ASSERT_EQUAL_INT(0, g_presses);
}

void test_hold_and_release_accept_only_modifiers(void) {
  expect_ack("hold ctrl+shift", 0);
  TEST_ASSERT_EQUAL_HEX8(KEYMOD_CTRL | KEYMOD_SHIFT, g_held);
  expect_ack("release shift", 0);
  TEST_ASSERT_EQUAL_HEX8(KEYMOD_CTRL, g_held);
  expect_ack("hold a", 1);
  expect_ack("release bogus", 1);
  expect_ack("release all", 0);
  TEST_ASSERT_EQUAL_HEX8(0, g_held);
}

void test_media_reports_unknown_actions(void) {
  expect_ack("media mute", 0);
  expect_ack("media play", 1);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_macro_run_sends_one_ack_with_the_macro_result);
  RUN_TEST(test_macro_run_inside_a_macro_is_rejected);
  RUN_TEST(test_macro_run_is_blocked_when_not_armed);
  RUN_TEST(test_macro_define_validates_slot_and_truncates_body);
  RUN_TEST(test_type_stops_at_the_closing_quote);
  RUN_TEST(test_type_keeps_escaped_quotes);
  RUN_TEST(test_chain_runs_every_step_with_one_ack);
  RUN_TEST(test_chain_separators_inside_quotes_are_text);
  RUN_TEST(test_chain_stops_at_the_first_failure);
  RUN_TEST(test_chain_checks_safety_before_every_step);
  RUN_TEST(test_macros_store_and_run_chains);
  RUN_TEST(test_ble_name_is_parsed_and_capped);
  RUN_TEST(test_mouse_command_names);
  RUN_TEST(test_press_runs_key_combinations);
  RUN_TEST(test_press_separates_digit_keys_from_hold_time);
  RUN_TEST(test_press_rejects_what_it_cannot_do);
  RUN_TEST(test_hold_and_release_accept_only_modifiers);
  RUN_TEST(test_media_reports_unknown_actions);
  return UNITY_END();
}
