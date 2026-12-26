// Compiles the real key press helpers against the host stubs in test/stubs.
#include <unity.h>

#include "../../src/InputHelpers.cpp"
#include "../../src/Utils.cpp"

Stream Serial;
Stream *BLE_SERIAL = nullptr;
HostKeyboard Keyboard;
HostMouse Mouse;

static void press(uint8_t mods, uint8_t key) {
  const KeyCombo combo = {mods, key, 50};
  for (bool &k : Keyboard.wasDown)
    k = false;
  press_keys(combo);
}

void setUp(void) { release_all_keys(); }
void tearDown(void) {}

void test_press_uses_and_releases_every_key(void) {
  press(KEYMOD_CTRL | KEYMOD_SHIFT, SK_ESC);
  const uint8_t keys[] = {KEY_LEFT_CTRL, KEY_LEFT_SHIFT, KEY_ESC};
  for (uint8_t key : keys) {
    TEST_ASSERT_TRUE(Keyboard.wasDown[key]);
    TEST_ASSERT_FALSE(Keyboard.down[key]);
  }
  press(KEYMOD_GUI, 'c');
  TEST_ASSERT_TRUE(Keyboard.wasDown['c']);
  TEST_ASSERT_FALSE(Keyboard.down['c']);
  press(0, SK_F1 + 11);
  TEST_ASSERT_TRUE(Keyboard.wasDown[KEY_F1 + 11]);
}

void test_press_keeps_held_modifiers_down(void) {
  hold_modifiers(KEYMOD_CTRL | KEYMOD_SHIFT);
  press(KEYMOD_CTRL | KEYMOD_ALT, 'c');
  TEST_ASSERT_TRUE(Keyboard.down[KEY_LEFT_CTRL]);
  TEST_ASSERT_TRUE(Keyboard.down[KEY_LEFT_SHIFT]);
  TEST_ASSERT_FALSE(Keyboard.down[KEY_LEFT_ALT]);
  press(0, '?');
  TEST_ASSERT_TRUE(Keyboard.down[KEY_LEFT_SHIFT]);
}

void test_released_modifiers_stay_released(void) {
  hold_modifiers(KEYMOD_CTRL | KEYMOD_SHIFT);
  release_modifiers(KEYMOD_CTRL);
  press(KEYMOD_CTRL, 'c');
  TEST_ASSERT_FALSE(Keyboard.down[KEY_LEFT_CTRL]);
  TEST_ASSERT_TRUE(Keyboard.down[KEY_LEFT_SHIFT]);
  release_all_keys();
  press(KEYMOD_SHIFT, 'a');
  TEST_ASSERT_FALSE(Keyboard.down[KEY_LEFT_SHIFT]);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_press_uses_and_releases_every_key);
  RUN_TEST(test_press_keeps_held_modifiers_down);
  RUN_TEST(test_released_modifiers_stay_released);
  return UNITY_END();
}
