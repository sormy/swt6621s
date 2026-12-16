# swt6621s-mirror

This branch holds the tool that keeps the `kickpi-*` branches; they hold only KickPi's files.

Each Monday a GitHub Actions workflow checks KickPi's OneDrive for a newer rk356x Linux SDK. A new
one becomes a branch `kickpi-<release>`:

- each SDK commit touching the SWT6621S driver or firmware, with its author, date and message;
- then the README, naming the new tarball, its MD5 and the driver's version.

The run stops without pushing when the tarball's MD5 differs from KickPi's, when a driver path's
tree differs from the SDK's tag, or when the last imported SDK commit is missing from the new
release's history.

## Set up

Scheduled workflows run from the default branch, so this branch is the repository's default.

1. On a computer with a browser, sign in with any Microsoft account, as KickPi shares the folder by
   link: `rclone authorize onedrive`. It prints a token.
2. Make the remote, rooted at KickPi's shared `RK356x_RK358x-SDK`, and check it lists the SDKs:

   ```sh
   rclone config create kickpi onedrive token '<token>' drive_type personal \
     drive_id D832352DE0858A2E root_folder_id 'D832352DE0858A2E!sdef9b01d1e9a4e6e91d66f19a41749d6'
   rclone lsl kickpi:linux
   ```

3. Store the remote as the secret `RCLONE_CONFIG`:
   `gh secret set RCLONE_CONFIG < ~/.config/rclone/rclone.conf`.
4. Make a fine-grained personal access token for this repository alone, with the Secrets permission
   read and write, and store it as the secret `SECRETS_TOKEN`. Each run renews the OneDrive token
   and writes it back to `RCLONE_CONFIG` with it.

## Run it by hand

```sh
gh workflow run mirror.yml                       # the newest release, pushed if new
gh workflow run mirror.yml -f release=rk356x-linux-2026092909 -f base=b731712 -f push=false
```

The second rebuilds a release already mirrored, from its first commit, without pushing: a check
that the import still reproduces the branch.

## Develop

`python3 -m unittest test_mirror`, `black -l 100` and `pyright` pass.
