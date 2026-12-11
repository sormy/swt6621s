# SWT6621S driver and firmware: KickPi's Linux SDK, pristine

The Seekwave SWT6621S SDIO Wi-Fi and Bluetooth driver and its firmware, exactly as KickPi ships them
in its Linux SDK. Nothing here is changed except this README. Patches belong on other branches.

## Source

| Item    | Value                                                                                                              |
| ------- | ------------------------------------------------------------------------------------------------------------------ |
| Page    | [KickPi K3B](https://www.kickpi.com/product/k3b/), "Source Code"                                                   |
| Folder  | [OneDrive](https://1drv.ms/f/c/d832352de0858a2e/IgAdsPnemh5uTpHWbxmkF0nWAVZrTQnTJWipgZ023A4ZHBo?e=IzMQEN), `linux` |
| Tarball | `rk356x-linux-2026092909.tar.gz`                                                                                   |
| MD5     | `d4afc991e1c5eb79ce9735c593f8e664`, as in KickPi's `rk356x-linux-2026092909.tar.gz.md5sum`                         |
| Driver  | `swt6621s_dev` `2.0.260303.eb237de`, from `genver.pl`                                                              |

The tarball holds the SDK's git repository. Two of its paths are kept, at their SDK paths:

| Path                                            | Holds                                  |
| ----------------------------------------------- | -------------------------------------- |
| `external/rkwifibt/drivers/ea6x21qx/`           | the driver, with the vendor's firmware |
| `external/rkwifibt/firmware/seekwave/ea6x21qx/` | the firmware KickPi's images install   |

The SDK's USB build of the driver, `external/rkwifibt/drivers/vs6621s-usb/`, is left out.

## History

Each SDK commit touching those paths is one commit here, with its author, date and message; the
committer is whoever imported it. The SDK commit is named in each message.

| Here      | SDK          | Date       | Change                                                    |
| --------- | ------------ | ---------- | --------------------------------------------------------- |
| `b731712` | `b9adaf98f3` | 2025-07-07 | driver added, `2.0.250611.022f652`                        |
| `07b21c7` | `cc60083f50` | 2026-04-02 | updated to `2.0.260303.eb237de`                           |
| `13cf6df` | `cd0b876808` | 2026-08-27 | suspend despite a busy chip; Bluetooth reopened on resume |

## Checking it

On a host with the tarball, compare the branch's tip with the SDK's last commit:

```sh
md5sum rk356x-linux-2026092909.tar.gz
mkdir sdk && tar -xzf rk356x-linux-2026092909.tar.gz -C sdk
mkdir pristine && git -C sdk archive HEAD -- \
  external/rkwifibt/drivers/ea6x21qx external/rkwifibt/firmware/seekwave/ea6x21qx |
  tar -x -C pristine
diff -r -x .git -x README.md pristine <this checkout>
```

The SDK repository needs about 13 GB unpacked.

## License

The driver's sources are GPL-2.0, per their SPDX headers. The firmware is Seekwave's binary as the
SDK ships it, with no license file of its own.
