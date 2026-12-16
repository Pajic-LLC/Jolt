# Jolt for iPhone — internal preview

This is a separate upstream-based research build, not Jolt's finished iOS client.

Reference: Rockykln/locsim, commit 4e91ba82e84fbd26e07fa1a3fe9f14be31f00f74 (MIT; upstream copyright and notices retained). Its idevice framework is pinned to v0.1.68 and its download checked against the SHA-256 listed in the upstream build instructions.

The reference variant keeps its upstream UI and only changes namespaces. The branded Jolt Lab variant adds the approved bolt icon, electric-blue tint, VICE pink onboarding accents, a first-run authorization and setup guide, and disables upstream survey submission. The underlying location engine and most upstream screens are unchanged. Both variants use the same lab bundle IDs and cannot be installed side-by-side. The reference workflow builds an unsigned device app; it uses no signing credentials and does not install or pair anything. A successful build is not hardware evidence.

## Why this design

A modern developer location override can revert when the developer session ends. Moving the session host onto the phone, using a local developer transport, is a distinct design from keeping a Mac alive over Wi-Fi. The reference project reports that a one-time computer setup and a local VPN extension can establish that session. Its current requirements include iOS 17.4+, Developer Mode, initial Wi-Fi connectivity and a compatible signed build. A paid developer team is required to sign its network extension. Persistence across app termination, iOS suspension, network changes and reboot must be tested; no unconditional persistence claim is made.

## Acceptance

Use a device you own and only test location-aware software with authorization. Check the reported location using the built-in Maps app at each checkpoint: baseline, wired, USB unplugged, host powered off, cellular only, screen lock, after clear. Compare to a non-sensitive target point. A background observation or a cached fix is not proof. Do not send a pairing record, private key, home coordinates or raw debug logs to GitHub. Clear the simulated location and independently verify real GPS at the end. Keep this experiment separate from production licensing and distribution until dependency/security review and hardware validation are complete.

The upstream has its own public TestFlight beta: https://testflight.apple.com/join/vyrbctky. This is an independent product, not a Pajic build. Use it as a comparative baseline only if you choose, and review its privacy and permission prompts. The goal is to test feasibility on current hardware before integrating an original Jolt-branded mobile UI.

References:
- https://github.com/Rockykln/locsim/tree/4e91ba82e84fbd26e07fa1a3fe9f14be31f00f74
- https://github.com/jkcoxson/idevice
- https://doronz88.github.io/pymobiledevice3/latest/cli/developer/

## Prepare a signed development build locally

From your Jolt checkout on a Mac with Xcode 27.0 or later and XcodeGen:

    python3 ios-mobile-lab/bootstrap.py --open

The bootstrap prepares the branded variant by default and verifies the pinned framework checksum. The unbranded reference build is for CI comparison only. Select your paid Apple Developer team in Xcode for the application, packet-tunnel extension and widgets extension, then choose your own iPhone as destination and run. The team can also be specified locally with --team TEAMID. The generated project is in ios-mobile-lab/.work/jolt-lab/LocSim.xcodeproj. Only one iPhone app is installed. The VPN and widget extensions are embedded in the app. No separate verifier is required. Use --reuse to reopen an existing prepared project without rebuilding its source; this does not update the existing checkout. Do not commit the generated workspace, provisioning profiles or pairing material. Follow the app's own authorized pairing flow. The onboarding guide does not perform pairing itself.

The branded lab disables the optional upstream survey, but the remaining upstream features and network calls have not yet undergone a complete dependency/privacy audit. The branded app is not a production release.

According to the pinned upstream README, the initial local connection needs Wi-Fi; an established session can continue on cellular. Clearing or closing the mobile session restores real location and starting a new session requires Wi-Fi again. This is a reported upstream behavior, not a Jolt hardware test result. Do not assume a simulated location survives force-quit or reboot.

CI builds both variants without signing; a signed iPhone install and independent physical observations remain required. See the hardware validation matrix. The separate verifier is an optional internal engineering tool, not part of the user installation.

### Xcode 27.0 compatibility preview

The bootstrap accepts Xcode 27.0 with the iOS 27 SDK installed. Upstream raised its documented requirement for full iPhone Duo inner-screen layout; the upstream requirement change did not modify simulation code. Xcode 27.0 compilation and iOS 27.0 physical behavior are not certified until tested. The compatibility workflow must select an actual 27.0 toolchain and never silently substitute a newer SDK. On a Mac with an existing Jolt clone, pull the current branch and rerun bootstrap. An existing prepared workspace can be reopened with --reuse, which does not update its source.
