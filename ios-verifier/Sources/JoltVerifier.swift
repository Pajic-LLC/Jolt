import SwiftUI
import CoreLocation

struct Observation: Identifiable {
    let id = UUID()
    let checkpoint: String
    let started: Date
    let time: Date
    let fix: Date
    let latitude: Double
    let longitude: Double
    let accuracy: Double
    let source: String
    var fresh: Bool { fix >= started && time.timeIntervalSince(fix) >= -1 && time.timeIntervalSince(fix) <= 10 && accuracy >= 0 }
}

final class LocationMonitor: NSObject, ObservableObject, CLLocationManagerDelegate {
    private let manager = CLLocationManager()
    @Published var observations: [Observation] = []
    @Published var status = "Ready"
    @Published var running = false
    private var checkpoint = "Baseline"
    private var started = Date()

    override init() {
        super.init()
        manager.delegate = self
        manager.desiredAccuracy = kCLLocationAccuracyBest
        manager.distanceFilter = kCLDistanceFilterNone
    }

    func start(checkpoint: String) {
        self.checkpoint = checkpoint
        started = Date()
        running = true
        status = "Waiting for location"
        switch manager.authorizationStatus {
        case .notDetermined: manager.requestWhenInUseAuthorization()
        case .authorizedWhenInUse, .authorizedAlways: manager.startUpdatingLocation()
        default: status = "Location permission required"; running = false
        }
    }
    func stop() {
        running = false
        manager.stopUpdatingLocation()
        status = "Stopped"
    }
    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        guard running else { return }
        switch manager.authorizationStatus {
        case .authorizedAlways, .authorizedWhenInUse: manager.startUpdatingLocation()
        case .denied, .restricted: stop(); status = "Location permission denied or restricted"
        default: break
        }
    }
    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard running else { return }
        for location in locations {
            let source = location.sourceInformation.map {
                $0.isSimulatedBySoftware ? "Software simulated" : ($0.isProducedByAccessory ? "Accessory" : "Not flagged")
            } ?? "Source unavailable"
            observations.insert(Observation(checkpoint: checkpoint, started: started, time: Date(), fix: location.timestamp,
                latitude: location.coordinate.latitude, longitude: location.coordinate.longitude,
                accuracy: location.horizontalAccuracy, source: source), at: 0)
        }
        if observations.count > 500 { observations = Array(observations.prefix(500)) }
        status = "Receiving location updates"
    }
    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        status = error.localizedDescription
    }
    func report() -> String {
        let fmt = ISO8601DateFormatter()
        return (["checkpoint,checkpoint_started_utc,received_utc,fix_utc,latitude,longitude,accuracy_m,source,fresh"] +
            observations.reversed().map {
                [$0.checkpoint, fmt.string(from: $0.started), fmt.string(from: $0.time), fmt.string(from: $0.fix),
                String($0.latitude), String($0.longitude), String($0.accuracy),
                $0.source, String($0.fresh)].joined(separator: ",")
            }).joined(separator: "\n")
    }
}

struct ContentView: View {
    @StateObject private var monitor = LocationMonitor()
    @Environment(\.scenePhase) private var phase
    @State private var checkpoint = "Baseline"
    @State private var targetLat = ""
    @State private var targetLon = ""
    private let checkpoints = ["Baseline", "Wired", "USB disconnected", "Host off", "Cellular only", "After screen lock", "After reboot", "After clear"]
    private var target: CLLocation? {
        guard let lat = Double(targetLat), let lon = Double(targetLon), lat.isFinite, lon.isFinite,
              (-90...90).contains(lat), (-180...180).contains(lon) else { return nil }
        return CLLocation(latitude: lat, longitude: lon)
    }
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    HStack {
                        Image(systemName: "bolt.fill").foregroundStyle(Color(red: 0, green: 0.4, blue: 1))
                        Text("jolt").font(.system(size: 40, weight: .heavy)) +
                            Text(".").font(.system(size: 40, weight: .heavy)).foregroundColor(Color(red: 1, green: 0.18, blue: 0.58))
                    }
                    Text("Location verifier").font(.title2.bold())
                    Text(monitor.status).foregroundStyle(.secondary)
                    Picker("Test checkpoint", selection: $checkpoint) {
                        ForEach(checkpoints, id: \.self) { Text($0).tag($0) }
                    }.disabled(monitor.running)
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Expected test location (optional)").font(.headline)
                        TextField("Latitude", text: $targetLat).keyboardType(.numbersAndPunctuation).textFieldStyle(.roundedBorder)
                        TextField("Longitude", text: $targetLon).keyboardType(.numbersAndPunctuation).textFieldStyle(.roundedBorder)
                        if target == nil && (!targetLat.isEmpty || !targetLon.isEmpty) {
                            Text("Enter valid decimal coordinates.").font(.caption).foregroundStyle(.orange)
                        }
                    }.disabled(monitor.running)
                    if let fix = monitor.observations.first {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("\(fix.latitude, specifier: "%.6f"), \(fix.longitude, specifier: "%.6f")").font(.title3.monospaced())
                            Text(fix.source).font(.headline)
                            Text("Checkpoint: " + fix.checkpoint).font(.caption)
                            if let target = target {
                                let distance = target.distance(from: CLLocation(latitude: fix.latitude, longitude: fix.longitude))
                                Text("Distance from expected point: \(distance, specifier: "%.0f") m")
                                Text(fix.fresh && fix.checkpoint == checkpoint && fix.accuracy <= 100 ? (distance <= 100 ? "Fresh fix near target" : "Fresh fix outside target") : "Inconclusive — check freshness, accuracy and checkpoint").font(.caption).foregroundStyle(.secondary)
                            }
                            Text("Fix: \(fix.fix.formatted(date: .omitted, time: .standard))")
                            Text("Accuracy: \(fix.accuracy, specifier: "%.0f") m")
                            Text(fix.fresh ? "Fresh at receipt" : "Stale or invalid at receipt").foregroundStyle(fix.fresh ? Color.blue : Color.orange)
                        }.frame(maxWidth: .infinity, alignment: .leading).padding().background(.thinMaterial, in: RoundedRectangle(cornerRadius: 22))
                    } else {
                        Text("No location observations yet.").foregroundStyle(.secondary)
                    }
                    Button(monitor.running ? "Stop recording" : "Start recording") {
                        if monitor.running { monitor.stop() } else { monitor.start(checkpoint: checkpoint) }
                    }.buttonStyle(.borderedProminent).tint(.blue)
                    Text("No network connection required. Foreground recording only. Stop and reopen recording after a lock or background test. A source without a simulation flag does not prove a real GPS fix.").font(.footnote).foregroundStyle(.secondary)
                    HStack {
                        Text("\(monitor.observations.count) observations").font(.headline)
                        Spacer()
                        ShareLink(item: monitor.report()) { Label("Share CSV", systemImage: "square.and.arrow.up") }
                            .disabled(monitor.observations.isEmpty)
                    }
                    ForEach(monitor.observations.prefix(20)) { fix in
                        VStack(alignment: .leading) {
                            Text(fix.fix.formatted(date: .omitted, time: .standard)).font(.caption.monospaced())
                            Text("\(fix.latitude, specifier: "%.6f"), \(fix.longitude, specifier: "%.6f")").font(.subheadline.monospaced())
                            Text(fix.checkpoint + " · " + fix.source).font(.caption).foregroundStyle(.secondary)
                        }.frame(maxWidth: .infinity, alignment: .leading)
                        Divider()
                    }
                    Button("Clear observations", role: .destructive) { monitor.observations.removeAll() }
                }.padding(24)
            }.navigationTitle("Verify").navigationBarTitleDisplayMode(.inline)
        }.onChange(of: phase) { value in
            if value == .background { monitor.stop() }
        }
    }
}

@main struct JoltVerifierApp: App {
    var body: some Scene { WindowGroup { ContentView() } }
}
