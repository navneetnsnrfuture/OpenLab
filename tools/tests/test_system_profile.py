import unittest
from unittest.mock import patch
from tools.system_profile import report,physical_memory_bytes
class SystemProfileTests(unittest.TestCase):
    def test_mock_sanitized_capacity(self):
        with patch("tools.system_profile.platform.system",return_value="Linux"),patch("tools.system_profile.platform.machine",return_value="x86_64"),patch("tools.system_profile.os.cpu_count",return_value=8),patch("tools.system_profile.physical_memory_bytes",return_value=16*1024**3):
            r=report()
        self.assertEqual(r["logical_cpu_count"],8)
        self.assertEqual(r["physical_memory_bytes"],"17179869184")
        self.assertIsNone(r["gpu_vram_bytes"])
        self.assertNotIn("hostname",r)
    def test_unknown_and_nonallowlisted_architecture_not_reflected(self):
        with patch("tools.system_profile.platform.system",return_value="private-host-label"),patch("tools.system_profile.platform.machine",return_value="sensitive-id"),patch("tools.system_profile.os.cpu_count",return_value=None),patch("tools.system_profile.physical_memory_bytes",return_value=None):
            r=report()
        self.assertEqual(r["os_family"],"Other / unknown")
        self.assertEqual(r["architecture"],"Other / unknown")
        self.assertIsNone(r["logical_cpu_count"])
        self.assertIsNone(r["physical_memory_bytes"])
    def test_actual_runner_report(self):
        r=report()
        self.assertEqual(r["kind"],"local_hardware_capacity_snapshot")
        self.assertTrue(r["logical_cpu_count"] is None or r["logical_cpu_count"]>0)
        self.assertTrue(r["physical_memory_bytes"] is None or int(r["physical_memory_bytes"])>0)
        self.assertIsNone(r["disk_capacity_bytes"])
