# Jolt

Pajic Systems · engineering preview 0.6.0 · working name pending clearance.

Local device management workspace. Browser mode and an optional desktop webview shell are available from source; no signed native installer yet. No hardware compatibility or unplugged location persistence is certified.

## Run

Python 3.10+; no Python dependencies for the workspace.

    python -m jolt

Install libimobiledevice tools separately for USB discovery and diagnostics (macOS: brew install libimobiledevice). Connect and unlock your own device and accept its trust prompt. Windows requires compatible Apple USB drivers and libimobiledevice executables on PATH; not yet validated.

For experimental location testing only, install a compatible pymobiledevice3 CLI separately and use:

    python -m jolt --enable-location

Use Developer Mode and the developer services required by your provider version. Select the specific device, enter coordinates, explicitly acknowledge the test, then request a session. A running process or successful exit is not evidence that the GPS changed. Clear before unplugging and independently verify real GPS. If the provider fails, reconnect and use clear; do not assume the device has restored itself. Only one location session is supported per Jolt process. Untethered behavior is unknown. Closing the server terminates its managed process but cannot guarantee location restoration.

The local server uses a random port, loopback binding, host validation, a per-process request token and same-origin checks for writes. No telemetry. Maps are offline by default; optional online maps use MapTiler. The location provider is optional and not bundled; review its license and compatibility before distribution.

## Tests

    python -m unittest discover -s tests -v
    node --check jolt/web/app.js

## Scope
USB discovery, per-device battery and storage reporting where available, coordinate validation, fixed location requests and restoration, GPX export, light/dark/system themes, demo workspace, explicit unavailable states. Other modules are planned, not simulated as working. No physical hardware has been tested.

Provider references: https://doronz88.github.io/pymobiledevice3/latest/cli/developer/ and https://libimobiledevice.org/.

## Desktop mode

    python -m pip install -r requirements-desktop.txt
    python -m jolt.desktop

The shell uses the platform webview, not native widgets throughout. Windows needs WebView2; macOS needs a compatible Python/pywebview setup. Use --enable-location only for authorized device testing.

## Discovery-only desktop development check

For a local, reviewed development build, start `python -m jolt.desktop --discovery-only` (or pass `--discovery-only` to the locally developed desktop executable). This is deliberately **not** a location test. The window opens Overview and Diagnostics only, with real local device discovery; demo mode, virtual location controls, mobile setup, files, and external map/firmware lookups are unavailable. The loopback API accepts authenticated device inventory reads and static assets only, and rejects all write endpoints even with a valid request token. The normal desktop launcher is unchanged. `--discovery-only` and `--enable-location` cannot be combined.

Discovery-only lists locally reported USB and Wi-Fi device IDs (`idevice_id -l` / `-n`) and queries device metadata using `ideviceinfo -s` ([the upstream simple-connection option](https://github.com/libimobiledevice/libimobiledevice/blob/master/docs/ideviceinfo.1)). It does not perform an automatic pairing handshake, invoke `idevicepair`, or retry a protected read with a regular connection. The provider receives only basic platform executable/locale environment settings, not remote usbmuxd socket overrides ([upstream transport settings](https://github.com/libimobiledevice/libusbmuxd#environment)) or other alternate-provider selectors. Use trusted locally installed device utilities. A listed device is **detected**, not verified as paired or ready for location operations. Protected or unreadable values remain unavailable.

Use only a device you own and already trust. Record only whether the intended phone appeared and its model and transport if reported. Do not publish device identifiers or other device data. This check does not sign, install or change anything on the phone and cannot establish untethered location support. A locally built development app is not a signed/notarized distribution installer; do not override macOS security warnings.

## Online map and address search

Set your own MapTiler Cloud API key in the environment variable JOLT_MAPTILER_KEY before starting Jolt. No key is included. Activate online mode in the map workspace; tile coordinates and submitted place searches go to MapTiler, not device identifiers. Review provider usage terms, billing and attribution before commercial distribution. The offline view is a coordinate grid, not geographic imagery. The public Nominatim service is not used.

Automatic USB refresh runs every 12 seconds in Overview and Diagnostics while the app is visible and not interacting with controls. Battery cycle count and maximum capacity are shown only when the device exposes the relevant fields; missing values stay unavailable. No component authenticity claims.

## Desktop build previews

The Desktop preview workflow packages unsigned macOS and Windows applications via PyInstaller. Download artifacts from a successful GitHub Actions run. These are testing archives, not production installers; Apple drivers, libimobiledevice and the optional pymobiledevice3 CLI are installed separately and must be on PATH. No signing, notarization or production release yet.

## Device libraries

Files and Media provide read-only AFC directory output (Media starts at /DCIM). Backups inventories existing metadata in standard MobileSync folders, without decoding or exposing backup contents. Firmware queries IPSW.me on explicit request using the selected model identifier only; signing status is reported, not independently verified. No file transfer, backup creation, restore or firmware flashing is implemented. Hardware validation remains required.

## Location priority: unplugged versus untethered

For authorized tests only. Jolt now discovers trusted Wi-Fi sync devices as well as USB devices. On macOS, first pair your phone and enable "Show this iPhone when on Wi-Fi" in Finder; on supported Windows Apple device software enable Wi-Fi sync. Connect both to the same trusted network. Unplug and refresh Jolt, then select the network device and initiate a test request. Provider/network support varies; the displayed request transport describes discovery, not independently verified traffic. File and media modules still require USB. No automatic reapplication on disconnect is performed.

Modern DVT simulation is a live session according to upstream documentation; an unplugged phone with a reachable host is not fully untethered. Legacy commands can exit while the override remains, but Jolt never assumes this from exit status. Jolt Verify (ios-verifier/) is an independent iOS test companion to capture fresh Core Location observations with the computer disconnected. It does not simulate location itself. No supported mechanism for fully untethered modern iOS has been established in Jolt yet. Clear and verify real GPS after any test, and do not rely on simulated locations for navigation or emergency use.

Sources: https://doronz88.github.io/pymobiledevice3/latest/cli/developer/ and https://doronz88.github.io/pymobiledevice3/latest/guides/ios17-tunnels/.

## On-device location experiment

See [Jolt Mobile Lab](ios-mobile-lab/README.md) for the separately pinned MIT-licensed reference build. This is not a Jolt mobile release and is not signed or hardware-validated. The desktop adapter now explicitly selects USB or Wi-Fi transport and polls its provider state. Jolt Verify includes checkpoint labels and a fresh-fix/target-distance comparison. Actual persistence after host shutdown remains unverified.

## Desktop 0.7 corrective preview

The USB inventory now invokes the documented idevice_id -l (USB) and -n (network) commands. The prior --usb argument was invalid. Finder-launched macOS builds include common Homebrew and pipx paths; device utilities remain separately installed. The desktop opens in Virtual location with location testing available from the normal launcher, subject to explicit device authorization. The build workflow produces an unsigned DMG with an Applications shortcut. Street tiles and place search still need a configured MapTiler key; the offline grid is not a street map.

For the actual iPhone location app, prepare the branded Jolt Lab project with python3 ios-mobile-lab/bootstrap.py --open. Run the LocSim scheme (the internal Xcode target name) on your iPhone using your own paid Apple Developer team. The separate Jolt Verify project is optional engineering QA, not the mobile product. No physical iOS 27.0 persistence result has been established.

## Two-app product rule

Jolt ships as one Mac application and one iPhone application. The mobile app owns the local location session; the Mac is for setup and desktop control. Do not ask customers to install Jolt Verify, the upstream reference app, or extra diagnostic apps. The optional engineering verifier stays outside the normal installation path. iPhone extensions are packaged within Jolt, not separate apps. Use the existing Maps app for an initial check; fresh-fix evidence remains an internal release gate. For the mobile project, use python3 ios-mobile-lab/bootstrap.py --open. Signing and hardware validation remain pending.

### Mac-to-iPhone setup (internal preview)

The packaged Mac app now includes a prepared iPhone Xcode project and its checksum-pinned framework. Choose **Set up iPhone** in the Virtual location workspace to extract the project into your local Application Support folder and open Xcode. No separate Jolt download, source clone, Python installation, or verifier is required for this path. Select your own Apple Developer team and connected iPhone in Xcode and run the LocSim scheme (the installed app is named Jolt). The project remains unsigned until you sign locally; this does not automatically install the app or pair the phone. The desktop-only setup action is authenticated and never uploads credentials. The packaged setup flow and persistence on physical iOS 27.0 hardware remain unverified.
