# Secure Spaces

Work on one feature from two laptops without deploying a service. Start offline. Exchange only the selected cards using an approved file transfer method. Live chat is optional and needs a permitted direct route between devices. A private address alone cannot establish company network membership.

## First run

Each teammate runs this once from the repository root with Python 3.10+ and npm. In the published ZIP, point `team` at the installed `skills/team-desk` directory. Setup downloads packages, so use approved package sources. Keep the vault in a private local directory outside shared or synced folders.

```sh
team=plugins/pied-piper/skills/team-desk
python3 -m venv "$HOME/.pied-piper/env"
py="$HOME/.pied-piper/env/bin/python"
"$py" -m pip install --only-binary=:all: -r "$team/secure-requirements.txt"
"$py" -I "$team/scripts/lab.py" setup
```

## Start or resume

`JIRA-203` is a sample Jira ticket key. Replace it with your ticket key or a feature name. Both teammates must use the same ID. Reopen existing Spaces with their original IDs. Replace Aman with your own display name. Keep the terminal running. If you open another shell, set `team` and `py` again.

```sh
"$py" -I "$team/scripts/lab.py" canvas --space --secure \
  --feature JIRA-203 --name Aman --open
```

- By default the key lives in the OS keychain (macOS, Windows or Linux Secret Service). If it is unavailable, choose `--unlock passphrase` **when first creating the vault** and on every subsequent launch. Enter a long, unique passphrase in your own terminal. Never give it to an agent or a teammate. Each person uses their own key.
- Use the same feature ID, name, home path and unlock method when reopening. Losing the key can make the data unrecoverable. Stop with Ctrl+C. Closing a browser tab alone leaves the process running.
- Keep the local URL secret. It grants access while the process runs. The browser connects on loopback. There is no public invitation URL, cloud model, public discovery, remote preview or relay.
- Secure Spaces are separate from ordinary Spaces and Team Desk. The same feature ID does not copy your existing journal or enable automatic PR exports. Pin an approved excerpt as a card to include it in a handoff.

## Copy selected work into local Team Desk

Stop live sharing. Open **Devices → Hand off to Team Desk**. Select up to 20 resolved decisions, questions or actions. Preview the exact text and feature ID, check the consent box and select **Copy to Team Desk** within two minutes. If the vault changed, preview again. The same card type and text are skipped on a repeat import.

The selected text becomes a permanent **unencrypted** local journal entry in the same home and feature. Anyone with journal access may see it. It can appear in coding agent context and PR drafts. Revocation cannot remove this copy. No automatic sync occurs. Actions arrive pending and AI suggestions retain their label. No chat history, device names, attachments, proof fields or credentials are copied automatically. Review card text for sensitive content before approval.

## Invite a teammate

1. Aman opens **Devices → Invite teammate** and sends the pairing text to Maya through an approved company tool. It contains a name and public keys. It expires in 15 minutes.
2. Maya chooses **Devices → Accept invitation**, pastes the text and sends the reply back. Aman pastes it into **Compare codes**.
3. Compare **all four groups** over a separate trusted conversation, such as a call to a known number. If they differ, stop and start again. Each person chooses **Confirm device** only after matching. Names come from the participants. Pairing verifies the device keys, without checking employee identity or SSO.
4. Pairing shares no cards. Verify each device separately. Choose **Revoke** to stop a session and reject further exchanges with that device. This cannot erase prior copies or recall files already sent.

## Share work across time zones

- Choose **Devices → Send update**, check the recipient and fingerprint, then select individual cards, evidence or deletions. Download the encrypted `.piper` file. Deliver it through a company-approved method that permits this data and both locations. Without such a method, keep the Space local.
- The recipient chooses **Open update → Review update → Apply update**. The file includes selected card fields, layout, relationship IDs and version metadata. It omits chat history and private notes. The recipient can share imported cards onward.
- Separate changes merge automatically. Open **Devices** to review competing versions of the same card. Choose a version, edit if needed and send the result back. An older update cannot resurrect a newer deletion. The original sender can also receive your edits.
- A Space holds up to 100 visible cards, 500 distinct card IDs including deletions, 16 paired devices and 100 recent messages. Updates have a 2 MB limit. Keep sensitive content out of display names, feature IDs, screenshots and shell arguments.

## Optional live session

Only use company-approved devices, endpoints and ports with existing private reachability. No change to firewall, VPN or Zscaler settings is required by the offline workflow. If networking is blocked, stay with encrypted updates. Do not expose a port publicly.

Restart each Space with the corresponding extra arguments. These are example addresses only.

| Device | Extra arguments |
| --- | --- |
| Aman | `--direct listen 10.8.0.12 10.8.0.34 49420` |
| Maya | `--direct connect 10.8.0.34 10.8.0.12 49420` |

On both devices choose **Devices → Go live → Start live sharing** for the verified peer. Wait for **Live** beside their name. Starting a session shares **the whole canvas** including imported cards, evidence, deletion markers and future edits, plus typing activity and new messages in every channel. Previous chat and private Think Aloud notes stay local. A pinned excerpt becomes part of the canvas.

One peer at a time. **Stop live sharing** ends the session. Failure returns the Space to offline mode. A message composed offline is a local note. A connection loss may leave the last message undelivered. Confirm important decisions on the other device or send them as a card. There is no background message queue.

## Security boundaries

- The SQLite vault under `~/.pied-piper/secure` stores an authenticated encrypted payload using PyNaCl SecretBox. The filename is derived from the feature ID. Revision count, salt, timing and file size remain visible. Passphrase mode derives a key with Argon2id.
- Files are signed with Ed25519, then encrypted for a single recipient with an X25519 sealed box. The recipient checks the pairing, signature, feature and update ID. Replay protection relies on the retained local vault. Files have no automatic expiry or forward secrecy.
- Direct sessions use TLS 1.3 with pinned mutual device certificates and separate signing and encryption keys. Only explicit private IPv4 or loopback pairs are supported. A listener accepts the configured source address. No automatic network discovery or fallback occurs.
- This is an experimental implementation without an independent security audit. It assumes trusted devices, a trusted browser and approved transfer paths. It cannot enforce geography, company membership, central retention, or prevent copying by recipients or privileged local software. Use synthetic data for a pilot and obtain internal review before handling sensitive material.
- Secure mode disables hosted AI and automatic export to Team Desk. Use an approved coding assistant separately with context you choose. Never send it the local URL, keys, pairing text or vault.
