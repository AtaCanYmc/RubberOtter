# Firmware `PacketParser` / `FrameDecoder` Fuzzing

`fuzz_packet_parser.cpp` fuzzes the production `firmware/src/FrameDecoder.h` state machine used by `PacketParser.cpp`.

## Standalone ASan/UBSan Run (CI & Local)

```bash
make fuzz-firmware
```

## libFuzzer Run (Clang with libFuzzer)

```bash
clang++ -std=c++17 -O1 -g -fsanitize=fuzzer,address,undefined \
  firmware/fuzz/fuzz_packet_parser.cpp -o /tmp/fuzz_packet_parser
/tmp/fuzz_packet_parser -max_total_time=30
```
