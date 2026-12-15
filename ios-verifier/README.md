# Jolt Verify

Internal iPhone test companion; observes Core Location, does not set or spoof GPS. No network, accounts, device identifiers, or background collection. Observations stay in memory until cleared or the app is terminated; share CSV explicitly if desired. CSV includes precise coordinates: use only non-sensitive test points and redact before sharing.

On macOS with Xcode installed:

    brew install xcodegen
    cd ios-verifier
    xcodegen generate
    open JoltVerifier.xcodeproj

Select your own development team and iPhone, build and run. After initial installation, open the app manually, not from an attached debugger, during disconnect testing. Grant When In Use location permission. Capture a fresh observation before applying a test location, then after setting, unplugging, disabling Wi-Fi, and shutting down the host. The app does not record in background; reopen and start a fresh recording after a lock test. Do not infer success from cached fixes or absent source flags. Clear the override and independently verify the real location before ending tests. See ../docs/hardware-validation.md.

No physical device or signed companion build has been verified.
