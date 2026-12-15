# Hardware acceptance gate

Use a device you own and a location test app you control. Record device model, OS build, host OS, provider version, transport and time, without recording private identifiers or real home coordinates.

1. Verify real location baseline; enable developer services explicitly.
2. Set a test coordinate and independently verify actual location, including software-simulation source information where available.
3. Test USB unplug, then all network disconnect, then host shutdown; record the result independently after each condition. Repeat with screen lock, sleep and longer intervals.
4. Reconnect and clear after each experiment. Confirm real GPS again before ending the experiment. If reset fails, stop further tests and investigate recovery.
5. Test reboot separately; do not promise retention.
6. Repeat on each supported OS/provider/host combination.

Keep "unknown" distinct from "supported". A process exit, a command success or a UI state is never independent proof. No hardware acceptance results exist yet.
