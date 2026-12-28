# Changelog

## [1.9.1](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.9.0...rubber-otter-v1.9.1) (2026-12-28)


### Documentation

* update roadmap for 1.9.0, merge safety, and ADR 0002 ([#94](https://github.com/AtaCanYmc/RubberOtter/issues/94)) ([4f3bf79](https://github.com/AtaCanYmc/RubberOtter/commit/4f3bf7968188f1589e15b87a82faff4c66068338))

## [1.9.0](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.8.0...rubber-otter-v1.9.0) (2026-12-26)


### Features

* run chained commands and align mouse and macro commands with the firmware ([#84](https://github.com/AtaCanYmc/RubberOtter/issues/84)) ([2aaca17](https://github.com/AtaCanYmc/RubberOtter/commit/2aaca179c0ace0e02b524bad83b73b70274e4690))


### Bug Fixes

* align jiggler and macro list commands with the firmware ([#83](https://github.com/AtaCanYmc/RubberOtter/issues/83)) ([b77b685](https://github.com/AtaCanYmc/RubberOtter/commit/b77b6857af84e3ee60efb6e50eff22e89a27a714))
* **firmware:** move the pointer for trackpad packets instead of running them as commands ([#90](https://github.com/AtaCanYmc/RubberOtter/issues/90)) ([610a83a](https://github.com/AtaCanYmc/RubberOtter/commit/610a83aabc7b17ebcd350ac7a9c82ece1a32b5db))
* press key combinations and report rejected AI tool commands ([#88](https://github.com/AtaCanYmc/RubberOtter/issues/88)) ([f53a40a](https://github.com/AtaCanYmc/RubberOtter/commit/f53a40a82ae917da5c881636b7214ba62cc483cf))
* **python:** honor shared CLI options before subcommands and --simulate ([#81](https://github.com/AtaCanYmc/RubberOtter/issues/81)) ([8110921](https://github.com/AtaCanYmc/RubberOtter/commit/8110921da19139ff5ee5792cfe285545015cab90))
* **python:** remove the broken local dashboard page ([#85](https://github.com/AtaCanYmc/RubberOtter/issues/85)) ([2244bec](https://github.com/AtaCanYmc/RubberOtter/commit/2244bec7afdbf31cacea12f2327e46e4daf9a23b))


### Documentation

* refresh README, docs portal, and GitHub Pages site ([#80](https://github.com/AtaCanYmc/RubberOtter/issues/80)) ([e1443e0](https://github.com/AtaCanYmc/RubberOtter/commit/e1443e0a87e4dfe854caeb8a4624b4f2c169e839))
* rewrite the roadmap around what is left to do ([#87](https://github.com/AtaCanYmc/RubberOtter/issues/87)) ([7b14c83](https://github.com/AtaCanYmc/RubberOtter/commit/7b14c83b37df85c1be5bec95c0bebbbb465d5e8c))

## [1.8.0](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.7.0...rubber-otter-v1.8.0) (2026-12-13)


### Features

* **ci:** update GitHub Pages deployment to handle multiple artifact attempts ([48f1ad6](https://github.com/AtaCanYmc/RubberOtter/commit/48f1ad6e555224e65e9ee0f47003556831a29829))
* **enclosure:** add interactive 3D enclosure viewer with STL model support and translations ([a2777af](https://github.com/AtaCanYmc/RubberOtter/commit/a2777af4a55b724876a62a22ce3b454ce1e8c87e))
* **enclosure:** add print-ready lid STL and update documentation for print preparation ([b570014](https://github.com/AtaCanYmc/RubberOtter/commit/b570014c6676b1ada91bf233d82ebf6cc9804b33))
* **enclosure:** add Rev 1.2 enclosure models with enhanced features and updated documentation ([d990e8d](https://github.com/AtaCanYmc/RubberOtter/commit/d990e8da7392b396485110433ec6ecff87dee7cf))
* **enclosure:** enhance rendering performance and add depth buffering for improved visual fidelity ([268dbe9](https://github.com/AtaCanYmc/RubberOtter/commit/268dbe91ad6e87669b9b14d0362ccf5989398323))
* **hil:** add Pro Micro USB bench record and update testing documentation ([b603f17](https://github.com/AtaCanYmc/RubberOtter/commit/b603f17cd7164efbd5eb2f57a7d87f73e7635ba6))
* **i18n:** implement language support and dynamic text updates across the application ([27cf5d5](https://github.com/AtaCanYmc/RubberOtter/commit/27cf5d5fca3f02b4446a632c86c2de4b6b6743eb))
* **skills:** add skills section with links and translations in the documentation ([201441a](https://github.com/AtaCanYmc/RubberOtter/commit/201441a21d0d91450761f47b88df3ec8eff9cea3))

## [1.7.0](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.6.0...rubber-otter-v1.7.0) (2026-12-13)


### Features

* **docs:** add diagrams for hardware revisions, safety state machine, and accessibility workflow ([4a8a731](https://github.com/AtaCanYmc/RubberOtter/commit/4a8a7313bba5019986f72a3edc8e01eb21380c9e))
* **docs:** update website URLs and enhance documentation structure for RubberOtter 2.0 ([07f641e](https://github.com/AtaCanYmc/RubberOtter/commit/07f641e26e58655b37a47f3ec003953bf77e16fb))
* **safety:** implement physical confirmation policy and enhance safety commands ([352c9f9](https://github.com/AtaCanYmc/RubberOtter/commit/352c9f9e367a735a463d4a6d1a149fb400fc3df4))


### Code Refactoring

* **makefile:** streamline smoke-wheel command for improved readability ([927cb2c](https://github.com/AtaCanYmc/RubberOtter/commit/927cb2c1620e7865f123a1df8da29eb8b043fd75))

## [1.6.0](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.5.0...rubber-otter-v1.6.0) (2026-12-13)


### Features

* **accessibility:** introduce accessibility profiles and assistive automation workflows ([097ded9](https://github.com/AtaCanYmc/RubberOtter/commit/097ded9eaa2c9fe0f0b6c985dc8626d2c1a5e13e))
* **ci:** implement hardware-in-the-loop (HIL) testing workflow and documentation ([55324a4](https://github.com/AtaCanYmc/RubberOtter/commit/55324a49079ba1f0782106402965bc7d7e5adb7e))
* **simulator:** add VirtualRubberOtter for isolated testing and HIL support ([55324a4](https://github.com/AtaCanYmc/RubberOtter/commit/55324a49079ba1f0782106402965bc7d7e5adb7e))


### Bug Fixes

* **ci:** extend CI matrix to include Windows support ([55324a4](https://github.com/AtaCanYmc/RubberOtter/commit/55324a49079ba1f0782106402965bc7d7e5adb7e))
* **cli:** force UTF-8 stdout/stderr encoding for Windows cp1252 consoles ([826fef1](https://github.com/AtaCanYmc/RubberOtter/commit/826fef1b065606e780657bfcdd89779ea1aaa8a3))
* **docs:** update installation instructions for optional extras and simulator usage ([55324a4](https://github.com/AtaCanYmc/RubberOtter/commit/55324a49079ba1f0782106402965bc7d7e5adb7e))
* **security:** remove clear-text sensitive data from server and audit logs ([ff329cc](https://github.com/AtaCanYmc/RubberOtter/commit/ff329cc53383ba058330356ad6157dc20a86f137))


### Documentation

* **community:** add GitHub Discussion templates and link Wiki & Discussions in README ([91bcd66](https://github.com/AtaCanYmc/RubberOtter/commit/91bcd66de2a52d3e5427016ff06509b2d6e4aad4))
* **roadmap:** update milestones and focus areas for v1.5.0 and v1.5.1 ([6632f03](https://github.com/AtaCanYmc/RubberOtter/commit/6632f0372ccc755522e4916413baf8ef3d54e3e2))
* update AGENTS.md and README.md for improved clarity and additional resources ([92c23a4](https://github.com/AtaCanYmc/RubberOtter/commit/92c23a4107825596067f32a3b1943cf030c92359))

## [1.5.0](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.4.0...rubber-otter-v1.5.0) (2026-12-13)


### Features

* add AVR109 HEX flasher, release fetch, UART baud preset, and native tests ([578234b](https://github.com/AtaCanYmc/RubberOtter/commit/578234b84d0a6b5f538e64b6e0567669b00547a5))
* add otter-cli doctor, ACK latency telemetry, SHA256SUMS, and structured MCP errors ([a9a9918](https://github.com/AtaCanYmc/RubberOtter/commit/a9a99188a59dc1bd810b73881e56d873516f18a0))
* **firmware:** add selectable non-US HID keymap translation tables ([cd6a755](https://github.com/AtaCanYmc/RubberOtter/commit/cd6a7551eeede9087dcda32094ffe70f05b8d22a))
* **safety:** implement safety state management and emergency stop functionality ([d26eadf](https://github.com/AtaCanYmc/RubberOtter/commit/d26eadf4661070309b2c6c6c2a8c6d88bea581ee))
* **site:** add auto Caterina port detection and recovery guide ([c37da4e](https://github.com/AtaCanYmc/RubberOtter/commit/c37da4e709a5fce56a36847ca2ba66e6e691549a))
* **site:** embed YouTube launch video ([9a5a706](https://github.com/AtaCanYmc/RubberOtter/commit/9a5a70617825327380ecc68fc0820d572517c76d))
* **site:** redesign GitHub Pages flasher and docs with editorial UI ([62c768f](https://github.com/AtaCanYmc/RubberOtter/commit/62c768fb28832fc66398459bccf7d0b3e4f7ac58))


### Bug Fixes

* align macro define, remove stale files, fix MCP test, redirect serve to RubberDeck ([c0a7def](https://github.com/AtaCanYmc/RubberOtter/commit/c0a7def2e2907fd94f9296a62ba5a6e4881219dc))
* **ci:** parse avr-size Program/Data percentages in memory budget check ([be9f412](https://github.com/AtaCanYmc/RubberOtter/commit/be9f412e6332a4fc20d16c67d12734e44ed57b09))
* **ci:** update PlatformIO check to use source pattern for static analysis ([d8c326a](https://github.com/AtaCanYmc/RubberOtter/commit/d8c326af3e51d7cda162d8c6f4c543cba18f3977))
* **python:** resolve ruff lint violations and handle_doctor client bug ([3f101f0](https://github.com/AtaCanYmc/RubberOtter/commit/3f101f0bbb9e56cdc9a2fe0040bfea9f9b79aa5e))


### Code Refactoring

* improve code readability by reordering includes and formatting ([34d0a1d](https://github.com/AtaCanYmc/RubberOtter/commit/34d0a1d4bbae4d84f7cedfa0f8501fd39a882c06))


### Documentation

* add AGENTS.md with project overview and command instructions ([857624f](https://github.com/AtaCanYmc/RubberOtter/commit/857624fc9b5c387ca1a535eb712270eea2e46118))
* add Homebrew badge and installation instructions to README ([c67565d](https://github.com/AtaCanYmc/RubberOtter/commit/c67565d518d82597b6c659ea2aef4ab94baff153))
* add platform overview diagram to README ([9cb71ea](https://github.com/AtaCanYmc/RubberOtter/commit/9cb71eac779b95a938163e88eb83abf5ad49e689))
* add repository governance templates and site README ([cc1a6de](https://github.com/AtaCanYmc/RubberOtter/commit/cc1a6de46a8b92f93c1263529c09460ab0ae62f8))
* add RubberOtter vs RubberOrca comparison matrix ([4543baf](https://github.com/AtaCanYmc/RubberOtter/commit/4543bafdc7c61716ec57038c9157886e7750eb57))
* add Wireless HID and Stealth BLE hardware banners ([1106c30](https://github.com/AtaCanYmc/RubberOtter/commit/1106c309dbe48a1ec81a82152c95dc12f099308f))
* align ROADMAP, CONTRIBUTING, SECURITY, and architecture with v1.4.0 split ([0cd2da1](https://github.com/AtaCanYmc/RubberOtter/commit/0cd2da13eb4188e4aa6c7b25c3053ce4da094672))
* **hardware:** add BOM and 3D enclosure STL files ([b8a0987](https://github.com/AtaCanYmc/RubberOtter/commit/b8a0987a4dbb26bd3b9949601bb0e8f1d2fababb))
* link all technical docs in README ([b944375](https://github.com/AtaCanYmc/RubberOtter/commit/b9443756cddd578b8a60b9c49111702e75952298))
* link hardware BOM from hardware-wiring.md and clean heading ([433cece](https://github.com/AtaCanYmc/RubberOtter/commit/433cece5fa27bff61ba5b81b9f55dea3f643a2df))
* **roadmap:** update milestones, delivered items, and prioritized backlog ([aa1d185](https://github.com/AtaCanYmc/RubberOtter/commit/aa1d1850e73762e5472530d84fcbc064d2364a53))
* **site:** add Homebrew install command, PyPI links, and v1.4.0 version tag ([ce27eb1](https://github.com/AtaCanYmc/RubberOtter/commit/ce27eb1d210a54253cbc3813f9db69f0efcd7a1c))
* **site:** embed YouTube launch video in README and GitHub Pages ([ee8c43b](https://github.com/AtaCanYmc/RubberOtter/commit/ee8c43b3b985d1adbfdcb6fe0889bbf9640cb6d2))
* update architecture and MCP docs for v1.5-v1.6 features ([eabb005](https://github.com/AtaCanYmc/RubberOtter/commit/eabb005729236ae790a86cac27d95b0faf6e69f0))
* upgrade Mermaid diagrams to editorial HTML and SVG ([f62e928](https://github.com/AtaCanYmc/RubberOtter/commit/f62e92825c0bde5cd154dba9f3b79555689cc08f))
* upgrade README with TOC, hardware BOM/STL links, and test commands ([bdd28c1](https://github.com/AtaCanYmc/RubberOtter/commit/bdd28c1603252c09339b90c3befc67f979d4685f))
* upgrade ROADMAP.md with structured product milestones ([f388149](https://github.com/AtaCanYmc/RubberOtter/commit/f388149e56c857694eadcf189bae00feedc5c640))

## [1.4.0](https://github.com/AtaCanYmc/RubberOtter/compare/rubber-otter-v1.3.0...rubber-otter-v1.4.0) (2026-11-22)


### Features

* add robots.txt, sitemap.xml, and llms.txt for improved SEO and documentation ([5bc8471](https://github.com/AtaCanYmc/RubberOtter/commit/5bc84711a9eaad7a98fc9732a649ce47a65b2dff))
* add Scanner and Text panels for enhanced BLE device interaction ([17c9d42](https://github.com/AtaCanYmc/RubberOtter/commit/17c9d42b2d5a75cb50e5d664bca8616dec9d343d))
* add target OS selection and update Bluetooth settings interface ([d750966](https://github.com/AtaCanYmc/RubberOtter/commit/d7509661845bb4da1fb002919c2567e4bda4375a))
* add vibration haptic trigger and update BLE device scanning interface ([e16ecb9](https://github.com/AtaCanYmc/RubberOtter/commit/e16ecb98456ce57105d8401f228b81820b0eb559))
* **brand:** add custom vector Rubber Otter logo and favicon SVG ([0757cc0](https://github.com/AtaCanYmc/RubberOtter/commit/0757cc0363df6fe8012f02c75b133118eed29a86))
* **capacitor:** integrate Ionic Capacitor with native iOS and Android packaging, CoreBluetooth and Haptics bridge ([4f2d65e](https://github.com/AtaCanYmc/RubberOtter/commit/4f2d65eb3df8aaca1add3c14b8073fa6817e92ea))
* **ci:** add GitHub Actions workflow for Node.js setup and dependency installation ([5929ec1](https://github.com/AtaCanYmc/RubberOtter/commit/5929ec13731c56d1f99d4bc162ff615828d0141a))
* **cli:** add unified Rubber Otter CLI tool, unit tests, and reference docs ([412956d](https://github.com/AtaCanYmc/RubberOtter/commit/412956df0e681b2e83e1f211b95cf5203c3d9ff6))
* enhance SecurityPanel with jiggler toggle and test pulse functionality ([deec0d5](https://github.com/AtaCanYmc/RubberOtter/commit/deec0d5258d1e92266b1e4edb1f0e34ed6e89393))
* enhance user interface with new controls for BLE name configuration, mouse actions, and macro management ([1afddde](https://github.com/AtaCanYmc/RubberOtter/commit/1afddde872845f10de2e94c72bcf4a9df60884cf))
* **favicon:** install RealFaviconGenerator icons and webmanifest ([c839bb5](https://github.com/AtaCanYmc/RubberOtter/commit/c839bb53ae8a038d471cf71d28bbb60686a61fec))
* **header:** embed desktop navigation tabs directly into header ([bcb1dfa](https://github.com/AtaCanYmc/RubberOtter/commit/bcb1dfae8f9162c0d0fc24443a8fa4c32f2c7413))
* **header:** move connect button from header into BLE scanner card in settings ([c2c2115](https://github.com/AtaCanYmc/RubberOtter/commit/c2c211517263ffd374cb4cda390081916042e439))
* **i18n:** add English, Turkish, German, French, and Spanish localization support ([20ec14c](https://github.com/AtaCanYmc/RubberOtter/commit/20ec14c04f1d92d8a3222db43fe9e0a6861d17e8))
* implement BLE support and enhance device connection handling in RubberOtter ([e338959](https://github.com/AtaCanYmc/RubberOtter/commit/e338959a1d788d892607d62fcef125a6b436ffc6))
* initial commit of RubberOtterPy package, Python SDK, CLI, Web Dashboard, and test suite ([78d758d](https://github.com/AtaCanYmc/RubberOtter/commit/78d758d231accb71fef5ccfd27440393812cf404))
* **mcp:** add Model Context Protocol server, AI agent tool registry, and CLI integration ([3009d7f](https://github.com/AtaCanYmc/RubberOtter/commit/3009d7ffadf39e1c18a16b884fb9619bf8a57bf1))
* **protocol:** add support for framed ASCII protocol and update settings ([798ea1b](https://github.com/AtaCanYmc/RubberOtter/commit/798ea1bfb80278ce9d98c983875bea44fd5291ac))
* **python:** import RubberOtterPy repository as python package ([c8dac0e](https://github.com/AtaCanYmc/RubberOtter/commit/c8dac0ece105bdb6699705d35235fb32407b8fa1))
* remove deprecated 'ffe0' service UUID from BLE connection settings ([6c4db2f](https://github.com/AtaCanYmc/RubberOtter/commit/6c4db2f4cb7b827e5edb1d7d6f06277e364ff8e5))
* **settings:** add dark mode, light mode, and system theme switcher ([d48dc71](https://github.com/AtaCanYmc/RubberOtter/commit/d48dc71e0e94c832712a4b7b7b54b8275cc2e7ae))
* **settings:** move BLE device scanner into settings panel and streamline navbar ([9876432](https://github.com/AtaCanYmc/RubberOtter/commit/98764326585091d8b9a5ce6e4a26058e46fab6ee))
* **web:** add desktop-exclusive hardware flasher tab with Web Serial API support ([3460bbd](https://github.com/AtaCanYmc/RubberOtter/commit/3460bbdbcec016abb83687cb69e951b02b84fa0e))
* **web:** complete redesign with Hallmark Dark Precision instrument theme and full responsive layout ([7ba23da](https://github.com/AtaCanYmc/RubberOtter/commit/7ba23dac09ea64ef7bbf14f6de66f0742281366a))
* **web:** import RubberOtterWeb repository as web package ([d1efe63](https://github.com/AtaCanYmc/RubberOtter/commit/d1efe630a0d974a5bcb203bd5f9ff7594e68fdeb))


### Bug Fixes

* **ble:** guard iOS simulator BLE unsupported state and prevent CBCentralManager API MISUSE ([78501ca](https://github.com/AtaCanYmc/RubberOtter/commit/78501ca8cfa225fca198b198844d05824e856847))
* **ble:** resolve iOS Web Bluetooth compatibility with native CoreBluetooth fallback & Bluefy browser assistant ([254faea](https://github.com/AtaCanYmc/RubberOtter/commit/254faeac40524d60bea7ba71fd49acf8e1b23d4d))
* **ci:** update project.license to syntax compliant with older PEP 621 setuptools schema ([a475265](https://github.com/AtaCanYmc/RubberOtter/commit/a4752650032abe48b93b608ae0b253d7520c0b26))
* **contrast:** resolve white-on-white active selection and icon contrast in dark mode ([5922a3f](https://github.com/AtaCanYmc/RubberOtter/commit/5922a3f4eb9b50d211bf54a3dd62f9b78b0230f5))
* **deps:** add Mouse library dependency to platformio.ini ([7182cad](https://github.com/AtaCanYmc/RubberOtter/commit/7182cad7e5764e7b107dbeb50f6ab9ea69e9bc19))
* **firmware:** enable USB Serial input processing and dual-ACK transmission ([a01c2d5](https://github.com/AtaCanYmc/RubberOtter/commit/a01c2d557974c97e40a2ee0ecbfd8fd51c43af35))
* **make:** add automatic venv provisioning and PEP 668 safe python dependency management ([5ccf110](https://github.com/AtaCanYmc/RubberOtter/commit/5ccf110722cdf296d10b56d54215ff802dcfec3b))
* **parser:** enable USB Serial polling in src/PacketParser.cpp and add CDC open delay in send_packet.py ([cfd4df6](https://github.com/AtaCanYmc/RubberOtter/commit/cfd4df68dcd0158c580a88ecd7b959beb8a46e9b))
* resolve code scanning alerts [#1](https://github.com/AtaCanYmc/RubberOtter/issues/1)-[#8](https://github.com/AtaCanYmc/RubberOtter/issues/8) in web APIs and text escaping ([3544809](https://github.com/AtaCanYmc/RubberOtter/commit/3544809e46ff81b127a8f77b7ce302dc33d31cd5))
* **scanner:** add SparkFun Pro Micro VID 1b4f:9206, BT05 match, and BLE deduplication ([3c6028c](https://github.com/AtaCanYmc/RubberOtter/commit/3c6028c9d28f99e1c9d4b7bf2427a49fd6331205))
* **security:** resolve CodeQL alerts for exception exposure and workflow permissions ([ac339f1](https://github.com/AtaCanYmc/RubberOtter/commit/ac339f1367c641f014e9f6b5c3d2c864690a8676))
* **theme:** resolve iOS dark mode specificity, safe area background bounce, and WebKit form styles ([ad7898a](https://github.com/AtaCanYmc/RubberOtter/commit/ad7898a199442ffc5ee3db8ae18dbed702f82e7e))
* **ui:** enhance dark mode logo visibility and icon contrast across panels ([d0409bb](https://github.com/AtaCanYmc/RubberOtter/commit/d0409bb1300d70ca600f5606daaf75884bd68082))


### Code Refactoring

* **firmware:** move firmware files into firmware/ directory ([ca968a5](https://github.com/AtaCanYmc/RubberOtter/commit/ca968a57dc1410a06d18441ff69652a1790cb163))
* **header:** remove theme toggle button from header ([9b2fef4](https://github.com/AtaCanYmc/RubberOtter/commit/9b2fef4a9170ab038b2fcf8919c64ae882b118f1))
* **monorepo:** separate web, ios, and android directories with dedicated build outputs ([65ee67f](https://github.com/AtaCanYmc/RubberOtter/commit/65ee67f68a862c0e5af4bd63c888a1a65819e2c5))
* update jiggler functionality and enhance command handling ([3ec0aaa](https://github.com/AtaCanYmc/RubberOtter/commit/3ec0aaaa20932ada350938d7a02d862df4527dd8))
* **web:** move hardware flasher access to settings and remove from header ([4bab30d](https://github.com/AtaCanYmc/RubberOtter/commit/4bab30d2b63b009a2e4a2a0be8750994f7fcad9a))


### Documentation

* add CI/CD pipeline overview to README.md ([13ee6a5](https://github.com/AtaCanYmc/RubberOtter/commit/13ee6a554c4c84ac24d8b9550e278a8d1115755a))
* add Code of Conduct, Contributing guidelines, License, README, and Security Policy ([d25619e](https://github.com/AtaCanYmc/RubberOtter/commit/d25619ef0797755290574c8b0520108041e70828))
* add comprehensive CAPABILITIES_AND_COMMANDS reference guide and update all SDK, CLI, Web App docs ([1af0665](https://github.com/AtaCanYmc/RubberOtter/commit/1af0665cccf8248b8bf02dbd26680f918e628efd))
* add comprehensive COMMANDS_AND_CAPABILITIES guide and link in README ([adc340e](https://github.com/AtaCanYmc/RubberOtter/commit/adc340e53b533f30e71db33730ab622adf6c9954))
* add comprehensive documentation for helper scripts and device scanner ([48398a4](https://github.com/AtaCanYmc/RubberOtter/commit/48398a4cc0e98646bfc0275077f313760d24c587))
* add PyPI badge to README ([57d55db](https://github.com/AtaCanYmc/RubberOtter/commit/57d55db848da6e252f3d3d676772f4199a748838))
* **assets:** add custom cyberpunk AI banners to all READMEs ([3f6e039](https://github.com/AtaCanYmc/RubberOtter/commit/3f6e039e868f13348246e4f8d2a8e524ea559d54))
* **governance:** professionalize repository documentation with well-document ([fa616fa](https://github.com/AtaCanYmc/RubberOtter/commit/fa616fa1cf9b330d4e649fa9d2ab83376576aaff))
* **readme:** add zero-install Web Flasher guide and architecture mapping ([157ef73](https://github.com/AtaCanYmc/RubberOtter/commit/157ef739d3acddcbb65601660aefefb39fb35440))
* update hardware wiring diagram and pin layout table for SoftwareSerial (Pin 8/9) ([594998a](https://github.com/AtaCanYmc/RubberOtter/commit/594998a1fee3d6d11955354e4997bd96c5c243b7))
* update logo in README and change banner to logo format ([e2b60f5](https://github.com/AtaCanYmc/RubberOtter/commit/e2b60f5fafc634b120ea2a2f0123896bfb177d66))
* update README with CI/CD release workflow details ([cf424a8](https://github.com/AtaCanYmc/RubberOtter/commit/cf424a882d1b3782aefe4cbb89c0af5d89356c0a))
* update README with mermaid diagrams for control flow and hardware wiring ([2131d55](https://github.com/AtaCanYmc/RubberOtter/commit/2131d55054a0b4a9c4ed6bc84b993a614aed17a9))
* update root and web READMEs with Capacitor native packaging and precision workstation features ([f3a54ad](https://github.com/AtaCanYmc/RubberOtter/commit/f3a54ada41f951320c361a10925e86a96bd9266b))
