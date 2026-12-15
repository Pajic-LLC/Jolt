# Jolt Mobile Lab — on-device reference experiment

This is a separate upstream-based research build, not Jolt's finished iOS client.

Reference: Rockykln/locsim, commit 4e91ba82e84fbd26e07fa1a3fe9f14be31f00f74 (MIT; upstream copyright and notices retained). Its idevice framework is pinned to v0.1.68 and its download checked against the SHA-256 listed in the upstream build instructions.

The reference keeps its upstream UI. The preparation script changes only the bundle, extension, and app-group namespaces for an isolated Pajic development build. The reference workflow builds an unsigned device app; it uses no signing credentials and does not install or pair anything. A successful build is not hardware evidence.

## Why this design

A modern developer location override can revert when the developer session ends. Moving the session host onto the phone, using a local developer transport, is a distinct design from keeping a Mac alive over Wi-Fi. The reference project reports that a one-time computer setup and a local VPN extension can establish that session. Its current requirements include iOS 17.4+, Developer Mode, initial Wi-Fi connectivity and a compatible signed build. A paid developer team is required to sign its network extension. Persistence across app termination, iOS suspension, network changes and reboot must be tested; no unconditional persistence claim is made.

## Acceptance

Use a device you own and only test location-aware software with authorization. Record fresh fixes in Jolt Verify at each checkpoint: baseline, wired, USB unplugged, host powered off, cellular only, screen lock, after clear. Compare to a non-sensitive target point. A background observation or a cached fix is not proof. Do not send a pairing record, private key, home coordinates or raw debug logs to GitHub. Clear the simulated location and independently verify real GPS at the end. Keep this experiment separate from production licensing and distribution until dependency/security review and hardware validation are complete.

The upstream has its own public TestFlight beta: https://testflight.apple.com/join/vyrbctky. This is an independent product, not a Pajic build. Use it as a comparative baseline only if you choose, and review its privacy and permission prompts. The goal is to test feasibility on current hardware before integrating an original Jolt-branded mobile UI.

References:
- https://github.com/Rockykln/locsim/tree/4e91ba82e84fbd26e07fa1a3fe9f14be31f00f74
- https://github.com/jkcoxson/idevice
- https://doronz88.github.io/pymobiledevice3/latest/cli/developer/
