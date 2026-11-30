import sys
import os
import subprocess
import shutil
import platform
import struct
import argparse

# Add current directory to path for package_addon import
sys.path.append(os.path.dirname(__file__))
import package_addon

HOST_PLATFORM = "windows" if sys.platform == "win32" else "linux" if sys.platform.startswith("linux") else None

# The CMake wrapper is Windows-specific. Linux builds must use the distro's
# normal CMake executable and toolchain.
if HOST_PLATFORM == "windows":
    os.environ["CMAKE"] = os.path.abspath("cmake_wrapper.bat")

# Set the native CMake environment overrides to bypass deprecation policies
os.environ["CMAKE_POLICY_VERSION_MINIMUM"] = "3.5"
os.environ["CMAKE_VAR_CMAKE_POLICY_VERSION_MINIMUM"] = "3.5"

WINDOWS_TARGETS = [
    ("x64", "x86_64-pc-windows-msvc"),
    ("x86", "i686-pc-windows-msvc"),
    ("arm64", "aarch64-pc-windows-msvc"),
]
LINUX_TARGETS = [
    ("x86_64", "x86_64-unknown-linux-gnu"),
    ("aarch64", "aarch64-unknown-linux-gnu"),
]

def get_target_info(target_name):
    """Determine target platform, binary source name, and output file extension."""
    if "windows" in target_name:
        return "windows", "p2p_webrtc.dll", ".pyd"
    elif "linux" in target_name:
        return "linux", "libp2p_webrtc.so", ".so"
    else:
        raise RuntimeError(f"Unsupported target triple: {target_name}")

def get_host_default_target(plat=None):
    """Detect host processor architecture and corresponding target for the specified platform."""
    if plat is None:
        plat = HOST_PLATFORM

    machine = platform.machine().lower()
    is_64bit = struct.calcsize("P") == 8

    if plat == "windows":
        if not is_64bit:
            return "x86", "i686-pc-windows-msvc"
        if "arm" in machine or "aarch64" in machine:
            return "arm64", "aarch64-pc-windows-msvc"
        return "x64", "x86_64-pc-windows-msvc"
    elif plat == "linux":
        if "arm" in machine or "aarch64" in machine:
            return "aarch64", "aarch64-unknown-linux-gnu"
        elif machine in ("x86_64", "amd64"):
            return "x86_64", "x86_64-unknown-linux-gnu"
        else:
            raise RuntimeError(f"Unsupported Linux host architecture: {machine}")
    else:
        raise RuntimeError(f"Unsupported platform: {plat}")

def prepare_zig_linux_env(target_name):
    """Set up cross-compilation environment for Linux targets on Windows using Zig."""
    if shutil.which("zig") is None or shutil.which("cargo-zigbuild") is None:
        raise RuntimeError(
            f"Cross-compilation for {target_name} on Windows requires 'zig' and 'cargo-zigbuild'.\n"
            "Please ensure Zig and cargo-zigbuild are installed and available in PATH."
        )

    env = os.environ.copy()
    existing_rustflags = env.get("RUSTFLAGS", "")
    env["RUSTFLAGS"] = f"{existing_rustflags} -C link-arg=-Wl,-rpath,$ORIGIN".strip()
    return env

def build_single_target(arch_folder, target_name):
    print(f"\n--- Building for target {target_name} ({arch_folder}) ---")

    platform_folder, source_name, extension = get_target_info(target_name)

    # Ensure rustup target is installed
    try:
        subprocess.run(["rustup", "target", "add", target_name], check=True)
    except Exception as e:
        print(f"Warning: Failed to run rustup target add {target_name}: {e}")

    env = os.environ.copy()
    use_zigbuild = False

    if platform_folder == "linux" and HOST_PLATFORM == "windows":
        print(f"Configuring Zig cross-compilation toolchain for {target_name}...")
        env = prepare_zig_linux_env(target_name)
        use_zigbuild = True
    elif platform_folder == "windows" and HOST_PLATFORM == "windows":
        _, host_target = get_host_default_target("windows")
        if target_name != host_target:
            # Cross-compiling on Windows (e.g. x64 host -> x86 or arm64 target):
            # pyo3-build-config treats all Windows targets as compatible with the host
            # unless PYO3_CROSS_PYTHON_* is set, which triggers target-specific
            # import lib generation via pyo3's generate-import-lib feature.
            env["PYO3_NO_PYTHON"] = "1"
            env["PYO3_CROSS_PYTHON_VERSION"] = "3.11"
            env["PYO3_CROSS_PYTHON_IMPLEMENTATION"] = "CPython"

    build_tool = ["cargo", "zigbuild"] if use_zigbuild else ["cargo", "build"]

    cmd = build_tool + [
        "--manifest-path", "rust_src/Cargo.toml",
        "--target", target_name,
        "--release"
    ]
    subprocess.run(cmd, env=env, check=True)

    native_path = os.path.join("rust_src", "target", target_name, "release", source_name)
    if not os.path.exists(native_path):
        raise FileNotFoundError(f"Could not find compiled binary at {native_path}")

    dest_dir = os.path.join("addon", "lib", platform_folder, arch_folder)
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, f"p2p_webrtc{extension}")

    print(f"Copying {native_path} to {dest_path}")
    shutil.copy2(native_path, dest_path)

def compile_and_copy(plat="host", build_all=False, specific_target=None):
    if plat == "host":
        plat = HOST_PLATFORM
    if plat is None:
        raise RuntimeError(f"Unsupported host platform: {sys.platform}")

    if specific_target:
        all_targets = WINDOWS_TARGETS + LINUX_TARGETS
        arch_map = {tgt: arch for arch, tgt in all_targets}
        arch_folder = arch_map.get(specific_target, specific_target.split("-")[0])
        build_single_target(arch_folder, specific_target)
        return

    targets_to_build = []
    if plat == "all":
        target_platforms = ["windows", "linux"]
    elif plat in ("windows", "linux"):
        target_platforms = [plat]
    else:
        raise ValueError(f"Unknown platform: {plat}")

    for p in target_platforms:
        if build_all:
            targets_to_build.extend(WINDOWS_TARGETS if p == "windows" else LINUX_TARGETS)
        else:
            targets_to_build.append(get_host_default_target(p))

    errors = []
    for arch_folder, target_name in targets_to_build:
        try:
            build_single_target(arch_folder, target_name)
        except Exception as e:
            print(f"Error building {target_name}: {e}")
            errors.append((target_name, str(e)))

    if errors:
        print(f"\nCompleted multi-target build with {len(errors)} error(s):")
        for target, err in errors:
            print(f"  - {target}: {err}")
        raise RuntimeError(f"Build failed for {len(errors)} target(s): {[t[0] for t in errors]}")

def package():
    # Run package function from package_addon.py
    package_addon.package()

def main():
    parser = argparse.ArgumentParser(description="Build and package advanced-nvda-remote add-on")
    parser.add_argument("--test", action="store_true", help="Run the test suite (cargo test and Python unit tests)")
    parser.add_argument("--platform", choices=["windows", "linux", "host", "all"], default="host",
                        help="Platform to build for (default: host)")
    parser.add_argument("--target", type=str, default=None, help="Specific cargo target triple to build")
    parser.add_argument("--all", action="store_true", help="Build all architectures for the selected platform")
    parser.add_argument("--compile-only", action="store_true", help="Only compile and copy native libraries, do not package")
    parser.add_argument("--package-only", action="store_true", help="Only package the add-on into .nvda-addon without compiling")
    args = parser.parse_args()

    if args.test:
        print("Running Python platform and unit tests...")
        test_result = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"])
        if test_result.returncode != 0:
            print("Python unit tests failed!")
            sys.exit(test_result.returncode)

        _, target_name = get_host_default_target()
        print(f"Running cargo test for target {target_name}...")
        cmd = [
            "cargo", "test",
            "--manifest-path", "rust_src/Cargo.toml",
            "--target", target_name,
            "--", "--nocapture", "--test-threads=1"
        ]
        try:
            subprocess.run(cmd, check=True)
            print("All tests completed successfully!")
            sys.exit(0)
        except Exception as e:
            print(f"Error running cargo tests: {e}")
            sys.exit(1)

    if not args.package_only:
        try:
            compile_and_copy(plat=args.platform, build_all=args.all, specific_target=args.target)
        except Exception as e:
            print(f"Error during compilation: {e}")
            sys.exit(1)

    if not args.compile_only:
        print("\nPackaging add-on...")
        package()

if __name__ == "__main__":
    main()
