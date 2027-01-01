# Sign a review and check it in CI

A verdict records that a named developer signed off on one exact patch after a private review. CI checks the signature and the patch. It uses the developer's existing SSH key and Git. There is no server and no stored secret.

## Set up once per repository

1. Commit `.piper/allowed_signers` to the default branch, one line per developer, as `email key-type public-key`. This is the standard OpenSSH format. Protect it with CODEOWNERS.
2. Copy [the workflow](assets/verdict.yml) to `.github/workflows/piper-verdict.yml`. Replace the placeholder with a plugin commit your team reviewed.
3. Make the check required in branch protection. Protect `.github/workflows` with CODEOWNERS too, since a PR can edit its own workflow.

## Sign a review

Finish [the private review](../coach/review.md) and keep the findings array in a local file outside the checkout. Commit the change. From the repository, preview the verdict, then sign it with the patch value from the preview. `PIPER` is the path to `scripts/piper.py`.

```sh
python3 -I "$PIPER" verdict sign --base origin/main --findings /tmp/findings.json --key ~/.ssh/id_ed25519
python3 -I "$PIPER" verdict sign --base origin/main --findings /tmp/findings.json --key ~/.ssh/id_ed25519 --approve PATCH
```

The developer runs the second command. An agent may prepare the findings and show the preview. It must not sign for anyone. Omit `--key` if Git `user.signingKey` points to an SSH key. Signing stops while a confirmed high or medium finding is open. Commit the new file in `.piper/verdicts` with the PR. It holds finding counts only, never their text.

## What expires a verdict

Any change to the patch does, including whitespace, file modes and binary files. A clean rebase keeps it because line numbers and blob IDs are ignored. A rebase that changes nearby context lines expires it. Sign again after another review.

| Exit | Meaning |
| --- | --- |
| 0 | Enough trusted developers signed this patch. Set `--minimum` to require more than one. |
| 1 | No valid verdict covers this patch. |
| 2 | The check could not run. Treat it as a failure. |

## What it does not prove

A verdict shows who signed and what they signed. It cannot show how careful the review was, and findings are supplied by the developer. Authors can sign their own changes, so keep required PR approvals for independent review. The patch is checked apart from newer changes on the base branch, so keep tests running on the merged result.
