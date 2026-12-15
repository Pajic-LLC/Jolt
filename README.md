# Jolt

Pajic Systems · engineering preview 0.3.0 · working name pending clearance.

Local device management workspace. This is an early browser-based implementation, not a native installer. No hardware compatibility or unplugged location persistence is certified.

## Run

Python 3.10+; no Python dependencies for the workspace.

    python -m jolt

Install libimobiledevice tools separately for USB discovery and diagnostics (macOS: brew install libimobiledevice). Connect and unlock your own device and accept its trust prompt. Windows requires compatible Apple USB drivers and libimobiledevice executables on PATH; not yet validated.

For experimental location testing only, install a compatible pymobiledevice3 CLI separately and use:

    python -m jolt --enable-location

Use Developer Mode and the developer services required by your provider version. Select the specific device, enter coordinates, explicitly acknowledge the test, then request a session. A running process or successful exit is not evidence that the GPS changed. Clear before unplugging and independently verify real GPS. If the provider fails, reconnect and use clear; do not assume the device has restored itself. Only one location session is supported per Jolt process. Untethered behavior is unknown. Closing the server terminates its managed process but cannot guarantee location restoration.

The local server uses a random port, loopback binding, host validation, a per-process request token and same-origin checks for writes. No telemetry or remote maps. The location provider is optional and not bundled; review its license and compatibility before distribution.

## Tests

    python -m unittest discover -s tests -v
    node --check jolt/web/app.js

## Scope
USB discovery, per-device battery and storage reporting where available, coordinate validation, fixed location requests and restoration, GPX export, light/dark/system themes, demo workspace, explicit unavailable states. Other modules are planned, not simulated as working. No physical hardware has been tested.

Provider references: https://doronz88.github.io/pymobiledevice3/latest/cli/developer/ and https://libimobiledevice.org/.
