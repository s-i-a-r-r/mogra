# Production release checklist

**[Pocket 0.3.0](https://github.com/s-i-a-r-r/mogra/releases/tag/v0.3.0)**　[Service CI](https://github.com/s-i-a-r-r/mogra/actions/workflows/mogra.yml) · [Android CI](https://github.com/s-i-a-r-r/mogra/actions/workflows/android.yml) · [Stable releases](https://github.com/s-i-a-r-r/mogra/releases)

## Python service

The [PyPI workflow](../.github/workflows/publish.yml) ships the Python service and CLI independently. Select `main` and enter the stable version in `pyproject.toml`. The workflow checks the current revision against service CI, builds the source archive and wheel, runs strict metadata checks, installs the wheel and tests it outside the checkout. The `pypi` job uses Trusted Publishing. Verify both file hashes against the build log on [PyPI](https://pypi.org/project/mogra-service/). No Android APK or signing secret is needed for this job.

## Android release

![Build with a test key, verify on ARM64, obtain owner approval and verify the signed download](assets/pocket-release.svg)

**0.3.0 released** · The maintainer reported nine physical ARM64 checks passed for [86b7b61](https://github.com/s-i-a-r-r/mogra/commit/86b7b617f5ece141a4f6e853c57ee0f3fc145ab0). The [approved release workflow](https://github.com/s-i-a-r-r/mogra/actions/runs/52421702286) signed the APK with the pinned certificate and verified the checksum after downloading it again. [Device results](device-test.md) · [Public certificate fingerprint](android.md#verify-a-release-download)

A version in the source tree identifies the build target. Only a published GitHub release with its APK and checksum is intended for installation. The signing workflow requires owner approval. Routine Android builds keep test APKs on the runner.

| Stage | Evidence required | Where to check |
| --- | --- | --- |
| 1 · Software | Both main workflows pass for the selected commit | [Test matrix](testing.md) |
| 2 · Hardware | A physical ARM64 phone passes the checks below at that same revision | Repository variable `ANDROID_DEVICE_TESTED_SHA` |
| 3 · Signing | Backed-up keystore, expected certificate and required reviewer | Protected `android-production` environment |
| 4 · Distribution | Signed APK and SHA256SUMS downloaded again and compared | [Manual release workflow](../.github/workflows/android-release.yml) |

## Physical device test

[Use the nine-case worksheet](device-test.md) to record expected and observed paths before entering any revision in GitHub.

Use a dedicated phone, synthetic data and a network you control. Keep packet captures and device identifiers local. Record the exact commit, Android version, CPU architecture, scope, actions and observed results. Run `bash android/build.sh` from a clean checkout and install only the local test APK on that phone with `adb install android/build/emulator.apk`. Remove old test installations first if necessary. Test signing identities change on each build.

| Check | Pass condition |
| --- | --- |
| Startup, denial and revocation | Pocket never indicates VPN active without permission. Verify the actual route before opening a sensitive app. Record when Android restores regular networking. |
| Browser and one app | Use a real browser and a separate app. Only the chosen package uses the room. Test redirects, tabs, external handlers and cached names. |
| System coverage | Verify both IP families, DNS and the upstream exclusion. Check for other traffic outside the intended scope. |
| Local Tor and room | Reach a controlled HTTPS endpoint with certificate validation. Reject a wrong hostname. Exercise controlled v3 onion and native sites using private fixtures. |
| Failures | Interrupt SSH or the provider, change networks, lock and resume the phone, and repeat start and stop. Check for direct fallback while the VPN is active. |
| Local data | Check logs, recent apps, backups and crash handling for the synthetic password, names or browser data. |

Stop on any unexplained traffic or failed check. After reviewing the evidence, a maintainer records the full 40-character commit in the repository variable. This is a human attestation. The workflow checks the revision and cannot verify the underlying physical observations. A different commit needs a new review.

## First Android signing key

**Existing MOGRA maintainers** · Skip first-time creation for this app. The original certificate is already [pinned](android.md#verify-a-release-download). An update must keep the established signing identity. The setup commands below apply only to a new installation of the release infrastructure.

| If this happens | Next action |
| --- | --- |
| Checking a backup | Restore a separate copy in a private directory. Use `keytool -list -v` with the password prompt. Compare the full certificate SHA-256, ignoring colons and case. |
| Setup returns 403 | Check the account, repository and Environments permissions. Inspect existing names before retrying. Keep credentials out of shell history. |
| Only some settings appear | Stop. Review the four names below and the certificate variable. Use the original identity and fill only missing entries. |
| The key or password may be exposed | Pause signing. Revoke affected automation credentials and review access and workflow history before authorizing another build. |
| Backup verification fails | Do not overwrite the original, generate a replacement or change the pin. Investigate before releasing. |

A temporary development workspace can expire. Keep an independent encrypted backup and its password in separate trusted locations. Never attach either to a support ticket.

Create the identity on a trusted machine with Python 3.11+, JDK 17 and the GitHub CLI. The computer that holds the backup can be different from the phone used for testing. Use the project root and a new directory outside the checkout.

```sh
python3 android/setup_signing.py create "$HOME/mogra-signing"
```

Choose a unique random password of at least 20 printable ASCII characters. Store it in a password manager. Back up `mogra-pocket.p12` to a separate encrypted drive, then verify the public certificate fingerprint. Keep the keystore and password out of chat, Git and Actions logs.

```sh
keytool -list -v -keystore "$HOME/mogra-signing/mogra-pocket.p12" -alias mogra-pocket
gh auth status
python3 android/setup_signing.py provision "$HOME/mogra-signing/mogra-pocket.p12" /path/to/backup/mogra-pocket.p12
```

Replace the last path with the mounted backup. Verify the GitHub account and the approved production environment first. The helper compares the files and tests the restored private key locally. After you confirm the certificate, it sends the four secrets and public certificate digest to `s-i-a-r-r/mogra` in `android-production`. It stops if signing settings exist. Run this once with exclusive admin access. If an upload is interrupted, inspect the environment for partial configuration and finish with the same identity. Do not generate another key. Device approval and publication remain separate.

## Signing and publishing

1. Use the repository's **android-production** environment. Restrict it to the `main` branch, require the owner's review and disable administrator bypass. Keep signing credentials separate from PyPI.
2. Store `ANDROID_KEYSTORE_BASE64`, `ANDROID_STORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` as environment secrets. Use the permanent Android app signing identity and maintain an independent encrypted backup. Never put keys or passwords in Git, issues, workflow inputs or chat.
3. Set the environment variable `ANDROID_CERT_SHA256` to the independently verified public certificate SHA-256, with 64 hexadecimal characters and no separators. The signer compares it before signing and checks the finished APK again.
4. Review the commit and test records. Choose **Release MOGRA Pocket** on main, enter the exact stable version and review the pending deployment. The build job has no signing credentials. The signing job has no repository write permission. The publication job receives the signed APK and digest.
5. [Verify the downloaded APK](android.md#verify-a-release-download), release tag, version, SHA256SUMS and signer before distributing the link. Existing tags are rejected. Preserve the signing identity and increase Android versionCode on every update. If verification fails, stop distribution and investigate before authorizing another release.

The build checks the [unsigned APK inventory](../android/verify_input.py) before creating the disposable emulator copy. It compares the input checksum before and after emulator tests. The protected job checks the downloaded input against that digest and repeats the inventory check before the step that uses the signing key. The certificate and alignment checks apply to the finished APK.

The build uses a separate random key only for testing. The protected signing step has no random-key fallback. An emulator pass does not establish hardware compatibility, device-wide leak prevention or anonymity. The Android client still needs a Tor provider or a forwarded room. Review [routing boundaries](android.md) before deployment.
