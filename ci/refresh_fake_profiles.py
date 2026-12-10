#!/usr/bin/env python3
# Python 3; Telegram-iOS 13.5 fake-profile refresh for TrollStore; iOS 15.0+ / ARM64.
from pathlib import Path
import base64
import datetime
import os
import plistlib
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
make_dir = root / "build-system" / "Make"
sys.path.insert(0, str(make_dir))
import GenerateProfiles

profile_dir = root / "build-system" / "fake-codesigning" / "profiles"
p12_path = root / "build-system" / "fake-codesigning" / "certs" / "SelfSigned.p12"
if not profile_dir.is_dir() or not p12_path.is_file():
    raise SystemExit("Official Telegram fake-codesigning inputs are missing")

identity = GenerateProfiles.get_signing_identity_from_p12(str(p12_path), "")
certificate_b64 = GenerateProfiles.get_certificate_base64_from_p12(str(p12_path), "")
certificate_der = base64.b64decode(certificate_b64)
keychain_name = GenerateProfiles.setup_temp_keychain(str(p12_path), "")

try:
    profiles = sorted(profile_dir.glob("*.mobileprovision"))
    if not profiles:
        raise SystemExit("No mobileprovision files found")

    expiration = datetime.datetime(2035, 12, 31, 23, 59, 59)
    created = datetime.datetime.utcnow()

    for source_path in profiles:
        decoded = subprocess.run(
            ["security", "cms", "-D", "-i", str(source_path)],
            check=True,
            stdout=subprocess.PIPE,
        ).stdout
        profile = plistlib.loads(decoded)

        entitlements = profile.get("Entitlements", {})
        application_identifier = entitlements.get("application-identifier", "")
        if not application_identifier.startswith("C67CF9S4VU.ph.telegra.Telegraph"):
            raise SystemExit(
                f"Unexpected application identifier in {source_path.name}: {application_identifier}"
            )

        profile["CreationDate"] = created
        profile["ExpirationDate"] = expiration
        profile["DeveloperCertificates"] = [certificate_der]
        profile.pop("DER-Encoded-Profile", None)

        with tempfile.TemporaryDirectory(prefix="luma-profile-") as temp_dir:
            temp_dir = Path(temp_dir)
            plist_path = temp_dir / "profile.plist"
            signed_path = temp_dir / source_path.name
            plist_path.write_bytes(plistlib.dumps(profile, fmt=plistlib.FMT_XML, sort_keys=False))

            subprocess.run(
                [
                    "security", "cms", "-S",
                    "-k", keychain_name,
                    "-N", identity,
                    "-i", str(plist_path),
                    "-o", str(signed_path),
                ],
                check=True,
            )
            subprocess.run(
                ["security", "cms", "-D", "-i", str(signed_path)],
                check=True,
                stdout=subprocess.PIPE,
            )
            os.replace(signed_path, source_path)

        print(f"Refreshed fake TrollStore profile: {source_path.name}")

    print(f"Refreshed {len(profiles)} profiles; expiry set to {expiration.isoformat()}Z")
finally:
    GenerateProfiles.cleanup_temp_keychain(keychain_name)
