#!/usr/bin/env python3
# Python 3; Telegram-iOS 13.5 source patcher; iOS 15.0+ / ARM64 target.
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()

def replace_once(path: Path, old: str, new: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one match in {path}, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

theme = root / "submodules/TelegramUIPreferences/Sources/PresentationThemeSettings.swift"
replace_once(
    theme,
    "public static var `default`: PresentationChatBubbleSettings = PresentationChatBubbleSettings(mainRadius: 16, auxiliaryRadius: 8, mergeBubbleCorners: true)",
    "public static var `default`: PresentationChatBubbleSettings = PresentationChatBubbleSettings(mainRadius: 16, auxiliaryRadius: 8, mergeBubbleCorners: true, bubbleMode: false)",
)
replace_once(
    theme,
    "return PresentationThemeSettings(theme: .builtin(.dayClassic), themePreferredBaseTheme: [:], themeSpecificAccentColors: [:], themeSpecificChatWallpapers: [:], useSystemFont: defaultUseSystemFont, fontSize: .regular, listsFontSize: .regular, chatBubbleSettings: .default, automaticThemeSwitchSetting: AutomaticThemeSwitchSetting(force: false, trigger: .system, theme: .builtin(.night)), largeEmoji: true, reduceMotion: false)",
    "return PresentationThemeSettings(theme: .builtin(.neutral), themePreferredBaseTheme: [:], themeSpecificAccentColors: [:], themeSpecificChatWallpapers: [:], useSystemFont: defaultUseSystemFont, fontSize: .regular, listsFontSize: .regular, chatBubbleSettings: .default, automaticThemeSwitchSetting: AutomaticThemeSwitchSetting(force: false, trigger: .system, theme: .builtin(.neutralNight)), largeEmoji: true, reduceMotion: true)",
)

media = root / "submodules/TelegramUIPreferences/Sources/MediaAutoDownloadSettings.swift"
source = media.read_text(encoding="utf-8")
pattern = re.compile(r"    public static let `default`: EnergyUsageSettings = \{.*?    \}\(\)", re.S)
replacement = """    public static let `default`: EnergyUsageSettings = {
        return EnergyUsageSettings(
            activationThreshold: 15,
            autoplayVideo: false,
            autoplayGif: false,
            loopStickers: false,
            loopEmoji: false,
            fullTranslucency: false,
            extendBackgroundWork: false,
            autodownloadInBackground: false
        )
    }()"""
source, count = pattern.subn(replacement, source, count=1)
if count != 1:
    raise SystemExit(f"Expected one EnergyUsageSettings.default block, found {count}")
media.write_text(source, encoding="utf-8")

replace_once(
    media,
    "return MediaAutoDownloadSettings(presets: presets, cellular: MediaAutoDownloadConnection(enabled: true, preset: .medium, custom: nil), wifi: MediaAutoDownloadConnection(enabled: true, preset: .high, custom: nil), downloadInBackground: true, energyUsageSettings: EnergyUsageSettings.default, highQualityStories: false)",
    "return MediaAutoDownloadSettings(presets: presets, cellular: MediaAutoDownloadConnection(enabled: true, preset: .low, custom: nil), wifi: MediaAutoDownloadConnection(enabled: true, preset: .medium, custom: nil), downloadInBackground: false, energyUsageSettings: EnergyUsageSettings.default, highQualityStories: false)",
)

build_file = root / "Telegram/BUILD"
replace_once(
    build_file,
    """    <key>CFBundleDisplayName</key>
    <string>Telegram</string>
    <key>CFBundleIdentifier</key>
    <string>{telegram_bundle_id}</string>
    <key>CFBundleName</key>
    <string>Telegram</string>""",
    """    <key>CFBundleDisplayName</key>
    <string>Luma</string>
    <key>CFBundleIdentifier</key>
    <string>{telegram_bundle_id}</string>
    <key>CFBundleName</key>
    <string>Luma</string>""",
)

icon_assets = root / "Telegram/Telegram-iOS/Telegram.icon/Assets"
plane = icon_assets / "Plane.svg"
plane.write_text("""<?xml version="1.0" encoding="UTF-8"?>
<svg width="1024px" height="1024px" viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg">
  <title>Luma</title>
  <g id="Luma" stroke="none" fill="none" fill-rule="evenodd">
    <path d="M256 250 C256 185 309 132 374 132 H650 C715 132 768 185 768 250 V574 C768 639 715 692 650 692 H476 L330 812 V692 H374 C309 692 256 639 256 574 Z" fill="#FFFFFF"/>
    <circle cx="414" cy="412" r="28" fill="#17233B"/>
    <circle cx="512" cy="412" r="28" fill="#17233B"/>
    <circle cx="610" cy="412" r="28" fill="#17233B"/>
  </g>
</svg>
""", encoding="utf-8")
icon_json = icon_assets.parent / "icon.json"
icon_source = icon_json.read_text(encoding="utf-8")
icon_source = icon_source.replace("display-p3:0.21569,0.68627,0.89020,1.00000", "display-p3:0.09020,0.12157,0.18824,1.00000")
icon_source = icon_source.replace("srgb:0.11373,0.57647,0.82353,1.00000", "srgb:0.16078,0.23922,0.37647,1.00000")
icon_source = icon_source.replace("srgb:0.00000,0.47843,1.00000,1.00000", "srgb:0.05098,0.09020,0.16078,1.00000")
icon_json.write_text(icon_source, encoding="utf-8")

make_py = root / "build-system/Make/Make.py"
replace_once(
    make_py,
    "            '--remote_cache_async',",
    "            '--remote_cache_async',\n            '--jobs=2',",
)

bazel_location = root / "build-system/Make/BazelLocation.py"
replace_once(
    bazel_location,
    """    if is_apple_silicon():
        arch = 'darwin-arm64'
    else:
        arch = 'darwin-x86_64'""",
    """    if is_apple_silicon():
        arch = 'darwin-arm64'
    else:
        arch = 'darwin-x86_64'
        if versions.bazel_version == '9.2.0':
            # SHA-256 from the official Bazel 9.2.0 GitHub release asset.
            versions.bazel_version_sha256 = '14c9bcb01303b38192e0e2895051c1bcf19bf89d7e416f5aeeeb48b6b624cfbf'""",
)

print("Luma patches applied: neutral bubbleless theme, reduced motion, low-energy defaults, Luma display name and icon.")
