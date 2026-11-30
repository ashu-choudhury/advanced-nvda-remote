import zipfile
import os

addon_dir = "addon"
output_path = "advanced-nvda-remote.nvda-addon"
fallback_path = "advanced-nvda-remote-new.nvda-addon"

def get_bundled_libraries():
    """Inspect addon/lib for bundled platform libraries."""
    bundled = {}
    lib_dir = os.path.join(addon_dir, "lib")
    if os.path.exists(lib_dir):
        for item in os.listdir(lib_dir):
            item_path = os.path.join(lib_dir, item)
            if os.path.isdir(item_path):
                # could be platform directory (windows, linux) or legacy arch directory (x64, x86, arm64)
                sub_items = [
                    f for f in os.listdir(item_path)
                    if not f.startswith(".") and not f.endswith((".pyc", ".tmp"))
                ]
                bundled[item] = sub_items
    return bundled

def get_manifest_platforms():
    """Parse platforms declared in manifest.ini."""
    manifest_path = os.path.join(addon_dir, "manifest.ini")
    if not os.path.exists(manifest_path):
        return []
    with open(manifest_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip().startswith("platforms"):
                _, _, val = line.partition("=")
                return [p.strip() for p in val.split(",") if p.strip()]
    return []

def package():
    target_path = output_path
    try:
        if os.path.exists(output_path):
            os.remove(output_path)
    except PermissionError:
        print(f"Warning: {output_path} is locked. Packaging to fallback: {fallback_path}")
        target_path = fallback_path
        if os.path.exists(fallback_path):
            try:
                os.remove(fallback_path)
            except Exception:
                pass

    total_files = 0
    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(addon_dir):
            for file in files:
                # Do not package temporary or hidden files
                if file.endswith(('.pyc', '.pyo', '.tmp')) or '__pycache__' in root or file.startswith('.'):
                    continue
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, addon_dir)
                zipf.write(file_path, arcname)
                total_files += 1

    print(f"Successfully packaged {total_files} files to {target_path}")

    # Report bundled libraries and compare with manifest
    bundled = get_bundled_libraries()
    declared_platforms = get_manifest_platforms()
    print("--- Package Summary ---")
    print(f"Declared platforms in manifest: {declared_platforms}")
    print(f"Bundled native libraries: {bundled}")

    missing_platforms = [p for p in declared_platforms if p not in bundled]
    if missing_platforms:
        print(f"Notice: The following declared platforms have no bundled native libraries: {missing_platforms}")
        print("For multi-platform distribution, ensure all platform libraries are built and staged into addon/lib/ prior to packaging.")
    else:
        print("All declared platform native libraries are present in the package!")

if __name__ == "__main__":
    package()
