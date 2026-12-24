"""Discovery-only uses a real local HTTP boundary with synthetic device data."""
import contextlib
import http.client
import io
import json
import plistlib
import subprocess
import threading
import unittest
from unittest.mock import Mock, patch

from jolt import desktop
from jolt.__main__ import make_server


class DiscoveryOnlyHTTP(unittest.TestCase):
    def setUp(self):
        self.server = make_server(desktop=True, discovery_only=True)
        self.worker = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
        self.worker.start()
        self.addCleanup(self.worker.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.headers = {"X-Jolt-Token": self.server.token,
                        "Origin": "http://" + self.server.authority,
                        "Content-Type": "application/json"}

    def request(self, method, path, headers=None, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request(method, path, headers=headers or {}, body=body)
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def test_mode_is_injected_before_scripts_load(self):
        status, data = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'name="jolt-mode" content="discovery-only"', data)
        self.assertNotIn(b"__MODE__", data)
        self.assertFalse(self.server.session.enabled)

    def test_only_authenticated_device_inventory_is_available(self):
        fixture = {"state": "ready", "devices": [{"id": "fixture", "status": "ready"}]}
        with patch("jolt.__main__.discover", return_value=fixture) as discover:
            self.assertEqual(self.request("GET", "/api/devices")[0], 403)
            discover.assert_not_called()
            status, body = self.request("GET", "/api/devices", self.headers)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), fixture)
            discover.assert_called_once_with(discovery_only=True)

    def test_discovery_http_uses_simple_reads_and_local_provider_environment(self):
        # Synthetic identifiers: exercise the real HTTP -> discovery -> subprocess
        # argv path, including USB/Wi-Fi deduplication and inaccessible fields.
        usb = "00008110-001234567890001A"
        wifi = "00008110-001234567890001B"
        unavailable = "00008110-001234567890001C"
        usb_info = ["ideviceinfo", "-u", usb, "-x", "-s"]
        wifi_info = ["ideviceinfo", "-u", wifi, "-x", "-s", "--network"]
        unavailable_info = ["ideviceinfo", "-u", unavailable, "-x", "-s", "--network"]
        outputs = {
            ("idevice_id", "-l"): (usb + "\n").encode(),
            ("idevice_id", "-n"): (usb + "\n" + wifi + "\n" + unavailable + "\n").encode(),
            tuple(usb_info): plistlib.dumps({"DeviceName": "Synthetic USB", "ProductType": "iPhoneFixture"}),
            tuple(usb_info + ["-q", "com.apple.mobile.battery"]): None,
            tuple(usb_info + ["-q", "com.apple.disk_usage"]): plistlib.dumps({"TotalDataCapacity": 100, "TotalDataAvailable": 25}),
            tuple(wifi_info): plistlib.dumps({"DeviceName": "Synthetic Wi-Fi"}),
            tuple(wifi_info + ["-q", "com.apple.mobile.battery"]): plistlib.dumps({}),
            tuple(wifi_info + ["-q", "com.apple.disk_usage"]): None,
            tuple(unavailable_info): None,
        }
        adversarial = {
            "PATH": "fixture-path", "SystemRoot": "fixture-systemroot", "LANG": "C",
            "USBMUXD_SOCKET_ADDRESS": "remote.invalid:27015", "usbmuxd_socket_address": "remote2.invalid:27015",
            "USBMUXD_SOCKET_PATH": "remote-socket", "LiBuSbMuXd_SoCkEt_AdDrEsS": "remote.invalid:27015",
            "PYMOBILEDEVICE3_UDID": "other-device", "PYMOBILEDEVICE3_TUNNEL": "remote.invalid",
            "NETMUXD_HOST": "remote.invalid", "HTTP_PROXY": "http://remote.invalid",
            "LD_PRELOAD": "untrusted-library", "DYLD_INSERT_LIBRARIES": "untrusted-library", "UNRELATED_SECRET": "not-for-tool",
        }
        def fake_cli(argv, **kwargs):
            self.assertIn(tuple(argv), outputs, "Unexpected provider or pairing command")
            self.assertFalse(kwargs.get("shell", False))
            self.assertTrue(kwargs["check"])
            self.assertEqual({k.upper(): v for k,v in kwargs["env"].items()},
                             {"PATH": "fixture-path", "SYSTEMROOT": "fixture-systemroot", "LANG": "C"})
            data = outputs[tuple(argv)]
            if data is None:
                raise subprocess.CalledProcessError(1, argv)
            return subprocess.CompletedProcess(argv, 0, stdout=data, stderr=b"")
        with patch.dict("os.environ", adversarial, clear=True), \
             patch("jolt.devices.shutil.which", return_value="fixture-tool"), \
             patch("jolt.devices.subprocess.run", side_effect=fake_cli) as cli:
            status, body = self.request("GET", "/api/devices", self.headers)
        self.assertEqual(status, 200)
        devices = json.loads(body)["devices"]
        self.assertEqual([(d["id"], d["status"], d["transport"]) for d in devices],
                         [(usb, "detected", "usb"), (wifi, "detected", "network"), (unavailable, "detected", "network")])
        self.assertEqual(devices[0]["model"], "iPhoneFixture")
        self.assertIsNone(devices[0]["battery"])
        self.assertEqual(devices[0]["free"], 25)
        self.assertIsNone(devices[1]["battery"])
        self.assertIsNone(devices[1]["free"])
        self.assertNotIn("model", devices[2])
        self.assertNotIn("battery", devices[2])
        self.assertCountEqual([tuple(call.args[0]) for call in cli.call_args_list], list(outputs))

    def test_normal_metadata_keeps_regular_provider_invocation(self):
        # The existing normal-mode behavior is deliberately outside this change.
        from jolt import devices
        argv = ["ideviceinfo", "-u", "00008110-001234567890001A", "-x"]
        with patch("jolt.devices.subprocess.run", return_value=subprocess.CompletedProcess(
                argv, 0, stdout=plistlib.dumps({"DeviceName": "Synthetic normal"}))) as cli:
            self.assertEqual(devices.plist(argv[2])["DeviceName"], "Synthetic normal")
        cli.assert_called_once_with(argv, capture_output=True, timeout=8, check=True)

    def test_location_setup_library_map_and_firmware_are_inaccessible(self):
        blocked_reads = ("/api/location", "/api/mobile/setup", "/api/library/media?device=fixture",
                         "/api/library/backups", "/api/library/firmware?device=fixture",
                         "/api/maps/config", "/api/maps/search?q=test", "/api/maps/tile/1/0/0")
        blocked_writes = ("/api/location/set", "/api/location/clear", "/api/mobile/setup",
                          "/api/devices", "/api/unknown")
        with patch.object(self.server.session, "status") as status, \
             patch.object(self.server.session, "request") as mutation, \
             patch("jolt.__main__.mobile_setup.open_project") as setup, \
             patch("jolt.__main__.maps.key") as map_key, \
             patch("jolt.__main__.maps.search") as search, \
             patch("jolt.__main__.maps.tile") as tile, \
             patch("jolt.__main__.library.catalogue") as firmware, \
             patch("jolt.__main__.library.backup_inventory") as backups, \
             patch("jolt.__main__.library.media_listing") as media:
            for path in blocked_reads:
                with self.subTest(path=path):
                    self.assertEqual(self.request("GET", path, self.headers)[0], 403)
            for path in blocked_writes:
                with self.subTest(path=path):
                    self.assertEqual(self.request("POST", path, self.headers, '{}')[0], 403)
            for provider in (status, mutation, setup, map_key, search, tile, firmware, backups, media):
                provider.assert_not_called()

    def test_conflicting_server_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            make_server(enabled=True, discovery_only=True)


class DesktopDiscoveryArguments(unittest.TestCase):
    def test_discovery_only_and_normal_use_distinct_server_modes(self):
        for args, enabled, discovery_only in ((["--discovery-only"], False, True), ([], True, False)):
            with self.subTest(args=args), \
                 patch.dict("sys.modules", {"webview": Mock()}), \
                 patch.dict("os.environ", {}), \
                 patch("jolt.desktop.make_server") as make, \
                 patch("jolt.desktop.threading.Thread"):
                make.return_value.authority = "127.0.0.1:1234"
                desktop.main(args)
                make.assert_called_once_with(enabled, desktop=True, discovery_only=discovery_only)
                make.return_value.session.close.assert_called_once_with()

    def test_conflicting_flags_are_rejected_before_launch(self):
        with patch("jolt.desktop.make_server") as make, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                desktop.main(["--discovery-only", "--enable-location"])
            self.assertEqual(error.exception.code, 2)
            make.assert_not_called()
