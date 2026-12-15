# Hardware acceptance gate

Use a device you own and a location test app you control. Record device model, OS build, host OS, provider version, transport and time, without recording private identifiers or real home coordinates.

1. Verify real location baseline; enable developer services explicitly.
2. Set a test coordinate and independently verify actual location, including software-simulation source information where available.
3. Test USB unplug, then all network disconnect, then host shutdown; record the result independently after each condition. Repeat with screen lock, sleep and longer intervals.
4. Reconnect and clear after each experiment. Confirm real GPS again before ending the experiment. If reset fails, stop further tests and investigate recovery.
5. Test reboot separately; do not promise retention.
6. Repeat on each supported OS/provider/host combination.

Keep "unknown" distinct from "supported". A process exit, a command success or a UI state is never independent proof. No hardware acceptance results exist yet.

## Persistence evidence matrix (0.4)

Record an independent on-device Core Location observation at each checkpoint. Use a test app with permission to read location and source information. Test with safety-critical navigation disabled and with a non-sensitive test point.

| Condition | Legacy developer service | Modern DVT session |
|---|---|---|
| Wired, host running | Unverified | Unverified |
| USB disconnected, Wi-Fi available | Unverified | Unverified |
| USB disconnected, Wi-Fi disabled | Unverified | Unverified |
| Host shut down, phone unlocked | Unverified | Unverified |
| Screen locked for 30 minutes | Unverified | Unverified |
| 24 / 48 / 72 hours | Unverified | Unverified |
| Device reboot | Unverified | Unverified |
| Clear and verified real location | Unverified | Unverified |

For each result, distinguish the last cached fix from newly timestamped location updates. Record provider version and exact iOS build, whether Developer Mode was enabled, whether an active developer tunnel remained, and whether the device returned to real location after clear. An absent source flag does not establish that a fix was real.

The currently integrated command-line provider is an experimental adapter, not a guarantee of support on any particular iOS version. Upstream describes the modern DVT simulate-location commands and developer tunnel prerequisites:
- https://doronz88.github.io/pymobiledevice3/latest/cli/developer/
- https://doronz88.github.io/pymobiledevice3/latest/guides/cli-recipes/

Do not turn a successful wired test into an untethered-support claim. If the session requires a live host or tunnel, classify it separately.

## First functional release gate: iPhone location after Mac disconnect

Status: BLOCKED — no signed physical iOS 27.0 run is recorded. Do not ask the owner to retest another cosmetic preview as a functional release.

Required on an owned test iPhone with the actual Jolt mobile app (not the optional verifier):

- Establish a trusted local session and explicitly choose a non-sensitive fixed test point.
- Confirm the point in an independent location-aware app such as Maps. Fresh fix evidence, rather than a static map pin, is required for engineering certification.
- Remove USB and shut down the Mac; the point must remain observable with the phone on cellular and with Jolt backgrounded for at least 30 minutes.
- Return to Jolt, select Restore Location and independently confirm that real GPS is restored. If restore fails, block release.
- Record the exact app revision, iOS build, time interval, permission state, connection state, and pass/fail/inconclusive, without pairing material or private coordinates.

App force-quit and phone reboot are separate scope; the pinned upstream session does not guarantee survival of either. Do not market either as supported. Automated compilation, mock tests and a successful command are insufficient to pass this gate.

Prioritize correcting setup, connection, clear and lifecycle faults before other modules or release packaging.
