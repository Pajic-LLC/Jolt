"""Apply a small reviewable UI-only overlay to the pinned reference.

Device service and pairing protocol are unchanged. Background permission bookkeeping is corrected.
"""
import json
import plistlib
from pathlib import Path

BLUE = "#0066FF"
PINK = "#FF2D95"

def replace_once(path, old, new):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=1:
        raise ValueError("Unexpected pinned source in "+str(path))
    path.write_text(s.replace(old,new,1),encoding="utf-8")

def apply(root):
    root=Path(root)
    app=root/"LocSim/App/LocSimApp.swift"
    replace_once(app, "            MapScreen()",
        """            JoltLabRoot {
                MapScreen()
            }
                .tint(Color(red: 0, green: 0.4, blue: 1))""")
    (root/"LocSim/App/JoltLabRoot.swift").write_text(SCREEN,encoding="utf-8")
    # Prefer the upstream, user-confirmed on-device setup on supported iOS versions.
    welcome=root/"LocSim/Views/WelcomeView.swift"
    replace_once(welcome, 'Text("A one-time setup, on this iPhone or with a computer and a USB cable.")',
        'Text("On this iPhone: complete the pairing confirmation in Settings. A computer is only needed if on-device setup is unavailable.")')
    replace_once(welcome, 'Text("With a Computer")', 'Text("Alternative: setup with a computer")')
    replace_once(welcome, 'String(localized: "Pair on This iPhone")', 'String(localized: "Set up on this iPhone")')
    # Keep upstream pairing protocol and confirmation unchanged.
    # Permission pending must not count as a running background session.
    keep=root/"LocSim/Session/KeepAlive.swift"
    replace_once(keep, "    private(set) var isRunning = false",
        "    private var requested = false\\n    private(set) var isRunning = false".replace("\\n","\n"))
    replace_once(keep, "        guard !isRunning else { return }\\n        isRunning = true".replace("\\n","\n"),
        "        guard !requested else { return }\\n        requested = true".replace("\\n","\n"))
    replace_once(keep, "        guard isRunning else { return }\\n        isRunning = false".replace("\\n","\n"),
        "        guard requested || isRunning else { return }\\n        requested = false\\n        isRunning = false".replace("\\n","\n"))
    replace_once(keep, "    private func begin() {\\n        onDeniedChange?(false)".replace("\\n","\n"),
        "    private func begin() {\\n        guard requested else { return }\\n        isRunning = true\\n        onDeniedChange?(false)".replace("\\n","\n"))
    replace_once(keep, "        guard isRunning else { return }\\n        switch manager.authorizationStatus".replace("\\n","\n"),
        "        guard requested else { return }\\n        switch manager.authorizationStatus".replace("\\n","\n"))
    source=keep.read_text(encoding="utf-8")
    denied='            onStatus?("Location permission denied, background keep-alive off")'
    if source.count(denied)!=2:
        raise ValueError("Unexpected background permission handlers")
    source=source.replace(denied, "            isRunning = false\n            manager.stopUpdatingLocation()\n            manager.allowsBackgroundLocationUpdates = false\n"+denied)
    keep.write_text(source,encoding="utf-8")
    # Publish actual background update state rather than treating the preference as evidence.
    session=root/"LocSim/Session/SimulationSession.swift"
    replace_once(session, "    @Published private(set) var backgroundDenied = false",
        "    @Published private(set) var backgroundDenied = false\n    @Published private(set) var joltBackgroundRunning = false")
    replace_once(session, "            Task { @MainActor in self?.backgroundDenied = denied }",
        """            Task { @MainActor in
                guard let self else { return }
                self.backgroundDenied = denied
                self.joltBackgroundRunning = self.keepAlive.isRunning
            }""")
    # Make the existing background option visible on the main location screen.
    # Respect system permission decisions; never imply that a live link proves GPS.
    screen=root/"LocSim/Views/MapScreen.swift"
    replace_once(screen, "    @AppStorage(SettingsKey.mapStyle)",
        "    @AppStorage(SettingsKey.keepAlive) private var joltBackground = true\n    @AppStorage(SettingsKey.mapStyle)")
    replace_once(screen, "            if session.backgroundDenied {", """            if !Demo.isOn && !session.isPreview {
                VStack(alignment: .leading, spacing: 8) {
                    Toggle("Keep location while using other apps", isOn: $joltBackground)
                        .font(.subheadline)
                        .onChange(of: joltBackground) { _, enabled in
                            if enabled { session.requestLocationPermission() }
                            session.keepAliveChanged(enabled)
                        }
                    if session.isClearing {
                        Text("Restoring location…")
                    } else if session.unclearedPlace != nil {
                        Text("Restoration was not confirmed. Retry Restore Location and check Maps.")
                            .foregroundStyle(.orange)
                    } else if session.state.isReconnecting || session.state.isFailure {
                        Text("Connection interrupted. Actual location is unconfirmed.")
                    } else if session.state == .active && session.linkOpen {
                        Text("On-device session connected. Verify the reported location in Maps.")
                    } else if session.state == .connecting {
                        Text("Establishing on-device connection…")
                    } else {
                        Text("No active simulation session.")
                    }
                    if session.backgroundDenied {
                        Text("Location access denied. Leaving Jolt may end the session.")
                    } else if !joltBackground {
                        Text("Background mode is off.")
                    } else if session.joltBackgroundRunning {
                        Text("Background location updates running. Persistence is not yet verified.")
                    } else {
                        Text("Background mode enabled; updates are not running yet.")
                    }
                }
                .font(.caption)
                .foregroundStyle(.secondary)
            }

            if session.backgroundDenied {""")
    replace_once(screen, "String(localized: \"Clear\")\n                Group {",
        "String(localized: \"Restore Location\")\n                Group {")

    project=root/"project.yml"
    s=project.read_text(encoding="utf-8")
    if s.count("INFOPLIST_KEY_CFBundleDisplayName: LocSim")!=3:
        raise ValueError("Unexpected display names")
    project.write_text(s.replace("INFOPLIST_KEY_CFBundleDisplayName: LocSim","INFOPLIST_KEY_CFBundleDisplayName: Jolt Lab"),encoding="utf-8")
    for rel in ("LocSim/Info.plist","LocSimTunnel/Info.plist","LocSimWidgets/Info.plist"):
        p=root/rel
        data=plistlib.loads(p.read_bytes())
        data["CFBundleDisplayName"]="Jolt Lab"
        p.write_bytes(plistlib.dumps(data,sort_keys=False))
    # Keep upstream source and license notices, but make its survey unreachable
    # even if an existing debug screen invokes send directly.
    survey=root/"LocSim/Session/Survey.swift"
    s=survey.read_text(encoding="utf-8")
    start=s.index("    static var isOpen: Bool {")
    end=s.index("    private static var offeredThisLaunch",start)
    s=s[:start]+"    static var isOpen: Bool { false }\n\n"+s[end:]
    start=s.index("    @MainActor\n    static func send(")
    end=s.index("    /// Debug screen:",start)
    s=s[:start]+"    @MainActor\n    static func send(_ answers: SurveyAnswers) async -> Outcome { .closed }\n\n"+s[end:]
    start=s.index("    static let endpoint =")
    end=s.index("    /// The server takes answers",start)
    s=s[:start]+s[end:]
    survey.write_text(s,encoding="utf-8")
    # The Icon Composer asset uses our existing approved bolt geometry.
    icon=root/"design/icon/AppIcon.icon"
    (icon/"Assets/pin.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 120 120">'
        '<path d="M62 13 L28 61 H57 L43 99 L100 44 H67 L82 13 Z" fill="#0066FF"/>'
        '<path d="M43 99 L100 44 H83 Z" fill="#FF2D95"/></svg>',encoding="utf-8")
    p=icon/"icon.json"
    data=json.loads(p.read_text(encoding="utf-8"))
    if len(data["groups"])!=2:
        raise ValueError("Unexpected icon groups")
    data["groups"]=data["groups"][:1]
    data["groups"][0]["name"]="Jolt bolt"
    data["groups"][0]["layers"][0]["position"]={"scale":1,"translation-in-points":[0,0]}
    data["fill-specializations"][0]["value"]={"linear-gradient":["srgb:0.96078,0.96863,0.98824,1.00000","srgb:0.85098,0.90980,1.00000,1.00000"]}
    data["fill-specializations"][1]["value"]={"linear-gradient":["srgb:0.04706,0.05490,0.07843,1.00000","srgb:0.09412,0.10980,0.14902,1.00000"]}
    p.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")

SCREEN = r'''import SwiftUI

struct JoltLabRoot<Content: View>: View {
    @AppStorage("jolt.lab.intro.v1") private var completed = false
    @State private var authorized = false
    @ViewBuilder let content: () -> Content

    private let blue = Color(red: 0, green: 0.4, blue: 1)
    private let pink = Color(red: 1, green: 45.0/255, blue: 149.0/255)

    var body: some View {
        Group {
            if completed {
                content()
            } else {
                NavigationStack {
                    ScrollView {
                        VStack(alignment: .leading, spacing: 22) {
                            HStack(spacing: 6) {
                                Image(systemName: "bolt.fill").foregroundStyle(blue)
                                Text("jolt").foregroundStyle(.primary)
                                Text(".").foregroundStyle(pink)
                            }.font(.system(size: 48, weight: .heavy))
                            Text("Mobile Lab").font(.largeTitle.bold())
                            Text("Independent location testing on your iPhone.")
                                .foregroundStyle(.secondary)
                            step("1", "Prepare your device", "Enable Developer Mode. On supported iOS versions, use the on-device setup and confirm in Settings.")
                            step("2", "Start a local session", "Allow the requested local network and VPN permissions. Initial connection requires Wi-Fi.")
                            step("3", "Verify away from the Mac", "Check the reported location in Maps after disconnecting. Ending the mobile session can restore real location.")
                            Toggle("I own or am authorized to test this device.", isOn: $authorized)
                            Button {
                                completed = true
                            } label: {
                                Text("Continue to setup").frame(maxWidth: .infinity)
                            }
                            .buttonStyle(.borderedProminent)
                            .tint(blue)
                            .disabled(!authorized)
                            Text("Internal engineering preview · Based on LocSim (MIT). Hardware persistence is not certified.")
                                .font(.footnote).foregroundStyle(.secondary)
                        }.padding(24).frame(maxWidth: 550)
                            .frame(maxWidth: .infinity)
                    }.navigationBarTitleDisplayMode(.inline)
                }
            }
        }
    }

    private func step(_ number: String, _ title: String, _ detail: String) -> some View {
        HStack(alignment: .top, spacing: 14) {
            Text(number).font(.headline).foregroundStyle(blue)
                .frame(width: 36, height: 36).background(blue.opacity(0.12), in: Circle())
            VStack(alignment: .leading, spacing: 5) {
                Text(title).font(.headline)
                Text(detail).font(.subheadline).foregroundStyle(.secondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(16).background(.thinMaterial, in: RoundedRectangle(cornerRadius: 22))
    }
}
'''
