# Going back

| Situation | Do this |
|---|---|
| New version does not start | Choose the older version in the menu |
| Make the older version the default | `python3 tools/usb-files.py menu /path/to/stick VERSION` |
| Remove the bad version | `python3 tools/usb-files.py remove /path/to/stick VERSION` |
| Stop using the stick | Unplug it |
| An update of the installed system does not start | Choose "previous boot image" in the start menu |
| Remove the installed system | [RECOVERY.md](../RECOVERY.md#remove-the-installed-system) |

`remove` refuses to delete the last intact version, and deletes only the five files it knows.

`surface-x2-mkuki`, which the installed system uses through `surface-x2-update-boot`, replaces the boot image in one step and keeps the replaced one
as `.old`. A second build replaces `.old` too, so once an image has started well, keep it:

```bash
sudo surface-x2-mkuki --mark-good --output FILE
```

That makes `FILE.good`, which later builds never touch.
