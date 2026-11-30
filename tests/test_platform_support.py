"""Platform-selection regressions that do not need NVDA or native libraries."""

import importlib.util
from pathlib import Path
import platform
import struct
import sys
import unittest


ROOT = Path(__file__).parents[1]
MODULE_PATH = ROOT / "addon" / "globalPlugins" / "advanced_nvda_remote" / "platform_support.py"


def load_module():
	spec = importlib.util.spec_from_file_location("platform_support_test", MODULE_PATH)
	module = importlib.util.module_from_spec(spec)
	assert spec.loader is not None
	spec.loader.exec_module(module)
	return module


class TestPlatformSupport(unittest.TestCase):
	def setUp(self):
		self.module = load_module()
		self.original_platform = sys.platform
		self.original_machine = platform.machine
		self.original_calcsize = struct.calcsize

	def tearDown(self):
		sys.platform = self.original_platform
		platform.machine = self.original_machine
		struct.calcsize = self.original_calcsize

	def test_linux_x86_64_uses_linux_library_directory(self):
		sys.platform = "linux"
		platform.machine = lambda: "x86_64"
		self.assertEqual(("linux", "x86_64"), self.module.native_platform_and_arch())

	def test_linux_arm64_uses_linux_library_directory(self):
		sys.platform = "linux"
		platform.machine = lambda: "aarch64"
		self.assertEqual(("linux", "aarch64"), self.module.native_platform_and_arch())

	def test_windows_legacy_architecture_is_preserved(self):
		sys.platform = "win32"
		platform.machine = lambda: "AMD64"
		struct.calcsize = lambda _: 8
		self.assertEqual(("windows", "x64"), self.module.native_platform_and_arch())

	def test_manifest_declares_both_platforms(self):
		text = (ROOT / "addon" / "manifest.ini").read_text(encoding="utf-8")
		self.assertIn("platforms = windows, linux", text)

	def test_linux_file_transfer_does_not_bind_windows_dlls_unconditionally(self):
		text = (ROOT / "addon" / "globalPlugins" / "advanced_nvda_remote" / "p2p_file_transfer.py").read_text(encoding="utf-8")
		self.assertIn('if sys.platform == "win32":\n    user32 = ctypes.windll.user32', text)
		self.assertIn("_linux_downloads_dir", text)

	def test_audio_disabled_on_linux_and_enabled_on_windows(self):
		sys.platform = "linux"
		self.assertFalse(self.module.is_audio_supported())

		sys.platform = "win32"
		self.assertTrue(self.module.is_audio_supported())

	def test_init_does_not_preload_libasound(self):
		text = (ROOT / "addon" / "globalPlugins" / "advanced_nvda_remote" / "__init__.py").read_text(encoding="utf-8")
		self.assertNotIn("bundled_asound", text)
		self.assertIn("For Linux, it is currently not supported.", text)



if __name__ == "__main__":
	unittest.main()
