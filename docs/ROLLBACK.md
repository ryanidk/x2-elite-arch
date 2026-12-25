# Going back

| Situation | Do this |
|---|---|
| New version does not start | Choose the older version in the menu |
| Make the older version the default | `python3 tools/usb-files.py menu /path/to/stick VERSION` |
| Remove the bad version | `python3 tools/usb-files.py remove /path/to/stick VERSION` |
| Stop using the stick | Unplug it |
| An update of the installed system does not start | Choose "last boot image that worked" in the start menu |
| Remove the installed system | [RECOVERY.md](../RECOVERY.md#remove-the-installed-system) |

`remove` refuses to delete the last intact version, and deletes only the five files it knows.

An installed system keeps three boot images on its boot partition:

| File in `EFI/Linux` | What |
|---|---|
| `arch-surface-x2.efi` | The current one |
| `arch-surface-x2.efi.good` | The last one that started. A service copies it there after each good start. It is "last boot image that worked" in the start menu |
| `arch-surface-x2.efi.old` | The one that the last build replaced, whether it worked or not. Not in the menu |

After a kernel update the kept image is for the older kernel, whose modules are removed after the first start of the new one. It starts, with
screen, keyboard and files, but without Wi-Fi or sound. That is enough to repair.
