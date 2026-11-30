"""Platform and architecture selection for bundled native modules.

This module deliberately has no NVDA imports so it can be checked outside a
running screen reader and before platform-specific modules are imported.
"""

import os
import platform
import struct
import sys


def native_platform_and_arch() -> tuple[str, str]:
	"""Return the add-on's native-library directory components."""
	if sys.platform == "win32":
		if struct.calcsize("P") == 4:
			return "windows", "x86"
		machine = platform.machine().lower()
		return "windows", "arm64" if "arm" in machine or "aarch64" in machine else "x64"
	if sys.platform.startswith("linux"):
		machine = platform.machine().lower()
		if machine in {"x86_64", "amd64"}:
			return "linux", "x86_64"
		if machine in {"aarch64", "arm64"}:
			return "linux", "aarch64"
		raise RuntimeError(f"Unsupported Linux architecture: {machine}")
	raise RuntimeError(f"Unsupported platform: {sys.platform}")


def native_library_dir(addon_root: str) -> str:
	platform_name, architecture = native_platform_and_arch()
	return os.path.join(addon_root, "lib", platform_name, architecture)


def is_audio_supported() -> bool:
	"""Return whether the audio/voice feature is supported on the current platform.

	Audio streaming depends on platform-specific audio backends. On Linux,
	the audio feature is disabled to eliminate ALSA/cpal dynamic library
	dependencies and avoid import errors on headless or non-ALSA systems.
	"""
	return not sys.platform.startswith("linux")

