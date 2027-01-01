# Review log

Six independent reviewers read the code, the original requirements and the upstream sources on 2026-12-24. They were not
told what the author thought of the design. None of them had hardware. P0 to P3 are defined in
[RISK-REGISTER.md](RISK-REGISTER.md).

## Cycle 1: independent review

| Sev | Finding | Found by | Resolution |
|---|---|---|---|
| P1 | The start-up image lacked the clock and USB PHY drivers. The tablet would never have found its stick | Kernel, packaging | Drivers added. `inspect-build.py` now follows every supplier in the device tree |
| P1 | The speaker limit could be passed through two mixer settings (opt-in tree only) | Kernel, hardware | Both locked. The mix path is turned down too. No sound card if a limit fails |
| P1 | systemd's stub stores a permanent UEFI variable if UEFI starts it directly | UEFI | Documented, `chainloader` forbidden by a test, VM cases for both ways |
| P1 | The install guide said no wrong drive could be picked, just after telling people to format one | Disks | Guide rewritten |
| P1 | Replacing a boot image had a moment without any image, and a second run lost the last good one | Disks | One rename, plus `--mark-good` |
| P1 | `usb-files.py remove` could delete the last intact version | Disks | Checks another version first |
| P1 | `make audit` could not pass, because it took reserved memory for a TPM path | Tests | Fixed and run |
| P1 | Documents claimed test results that did not exist yet | Tests | See [TESTING.md](TESTING.md) for what really ran |
| P1 | No way to update an installed system's kernel safely | Packaging | Open by design: installing is a later milestone. The kernel package no longer writes to `/boot` |
| P2 | The smaller configuration lost the camera and video drivers, which also kept their power on | Kernel | Restored and required by the policy |
| P2 | `efibc` and the kernel's start-up code could write UEFI variables past our patch | Kernel, hardware, UEFI | Both layers and the start-up code refuse |
| P2 | An unknown graphics speed grade unlocked the highest clocks | Hardware | Patch 9007 |
| P2 | The battery charge limit and the clock could be written | Hardware | Patches 9004 and 9005 |
| P2 | Raw I2C, SCMI, QCOMTEE and made-up temperatures were compiled in | Kernel, hardware | Compiled out |
| P2 | A function that writes firmware storage was still there | Hardware | Refuses (patch 9006) |
| P2 | The fix for wake-ups at every 1 % of battery was lost in the port | Packaging | Rule added |
| P2 | Board settings were ignored when building a boot image for an installed system, and broke other kernels' images | Disks, packaging | Used by `surface-x2-mkuki` only, and always |
| P2 | A stick without a partition table was never found | Disks, UEFI | Accepted |
| P2 | `pacman` did not work in the live system | Packaging | Configuration restored, keys made at start |
| P2 | Tree inspection counted nodes without checking their values. Safety patches could vanish unnoticed | Tests | Values checked, patches and settings named in the tests |
| P2 | The health check passed missing CPU sensors and 112 °C | Tests | Both fail |
| P2 | Several VM checks could not fail | Tests | Rewritten. Five cases added |
| P2 | `verify` ignored the loader and the menu | UEFI, tests | Both checked |
| P2 | BitLocker questions were described as a fault while Secure Boot is off | UEFI | Guides corrected |
| P2 | A crash with all messages shown left the tablet on | Tests | Restarts after 2 minutes |
| P2 | proot is no security boundary | Disks | Documented. The builder refuses to run outside a container or VM |
| P3 | Missing licences, build time stamp, unfinished sentence, same-day builds, interrupted downloads, wrong wording | All | Fixed |

Not changed: `RandomSeed` handling aside, the 770 Omarchy patches are used as they are. No kernel headers package is
built, so DKMS modules cannot be built.

## Cycle 2: safety and failures, on the built image

Two new reviewers read the first complete OLED image, its kernel and the guides on 2026-12-24. They were not told what the
author thought of them. No P0.

| Sev | Finding | Resolution |
|---|---|---|
| P1 | Linux set the power and fan profile in the embedded controller at every start, against this project's own promise | Driver left out |
| P1 | The start-up guide did not mention the open risk of the old UEFI version | A step of its own in [INSTALL.md](../INSTALL.md) |
| P2 | The battery alarm was stored in the embedded controller | Patch 9008 |
| P2 | After a crash of the USB-C processor Linux would shut it down and could not start it again | Patch 9012, health check, guide |
| P2 | A damaged boot image or device tree was started without a check | GRUB compares its hash. VM case with one changed bit |
| P2 | A frozen kernel was never restarted, though the risk register said so | Lockup detection restarts it. The register names what remains |
| P2 | systemd's installer, partitioner and enrolment services were listening | Removed or masked, checked in the image and in the VM |
| P2 | Building a second time failed, and the upgrade guide did not say why | Guide rewritten |
| P2 | An owner with only the tablet was not told that another computer is needed | Said in both guides |
| P2 | On some power chips the driver turns the automatic overheating shutdown off (raised as unclear) | Patch 9009: their limits are never written |
| P3 | Root could make read-only chip memory writable | Interface left out |
| P3 | The boot image was readable by root only, so normal users could not copy it | Fixed |
| P3 | `update` with swapped folders copied an old version over; a new loader was never mentioned | Refused; mentioned |
| P3 | The first menu entry starts after 10 seconds, before a new owner has chosen | Guide says to press a key |
| P3 | Steps in the validation list that could not be followed, no low battery warning, two false statements, missing rows | Fixed |

Found by the author's own tests in this cycle:

| Sev | Finding | Resolution |
|---|---|---|
| P1 | The rule that deletes the SSD driver also deleted `nvmem_*`, small on-chip memories the system needs | Exact names |
| P2 | The VM had no random number source, so systemd's stub could not have written its UEFI variable, and the check proved nothing | The VM now has one, and a partition type that provokes it |
| P2 | The check for `/dev/mem` and the like passed if any one of them was missing | Rewritten |
| P3 | Turning off was slow: the image built a shutdown RAM disk each time | Off |

Not changed: Linux restarts the audio and compute processors after a crash without a limit. A lesser kernel error (oops) does
not restart the tablet, so that it can be read. The chip's watchdog is not armed until it has been tested on the tablet.

## Cycle 3: the changes themselves

A ninth reviewer read everything changed since cycle 2 and compared it with the rebuilt kernel and image. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | Patch 9009 as first written could delay Linux's orderly shutdown on some power chips. Their own shutdown was not affected | Stage 2 counts as critical. The limits are logged |
| P2 | GRUB took an empty hash file for a match | Refused. VM case added |
| P3 | A kernel panic still stopped the USB-C processor | Not any more (patch 9012) |
| P3 | The check for listening services missed names with a hyphen. One more service could be started | Pattern widened, service masked |
| P3 | The VM's power-off check would have accepted a crash | It wants "Power down" and no panic |
| P3 | `update` took an older build from the same day | Compares day and number |
| P3 | The command that saves the report failed on a FAT stick | Fixed |
| P3 | Root could switch a temperature zone off, though the audit said no program could raise a limit | Read-only now (patch 9009) |

Found by the VM tests while they ran beside these fixes:

| Sev | Finding | Resolution |
|---|---|---|
| P1 | The first version of the empty-file fix used `&&`, which GRUB's language does not have. The menu would have offered nothing | Rewritten. GRUB's own syntax checker now runs in the unit tests, in CI and on the image |

Not changed: if a stick fails to read exactly the hash file once, and the boot image is damaged too, GRUB would start it.
`usb-files.py verify` finds such a stick.

## Cycle 4: following Omarchy

A tenth reviewer read the change to GNOME, speakers, Omarchy's power profiles, touch daemon and video driver, and our Mesa and
WebGPU settings, on 2026-12-24, and compared them with Omarchy's files. No P0.

| Sev | Finding | Resolution |
|---|---|---|
| P1 | Mesa could not be configured: Arch's build wrapper turns on options that need libraries we do not have | Options switched off |
| P1 | Git refused the downloaded sources in the build root, so packages from git could not be built | Allowed in that root only |
| P2 | The text said nothing plays without the limiters. A "Pro Audio" profile and direct access go around them | Said plainly everywhere. The kernel's -18 dB limit covers these |
| P2 | The WebGPU result was called Omarchy's result on this tablet. It came from another laptop with the same chip | Corrected |
| P2 | Two checks could not fail, and one in the VM depended on timing | Replaced |
| P3 | Two dependencies of the support package were missing | Added |
| P3 | The recovery guide said that no setting goes to the embedded controller. The power profile and the charge limit do | Corrected |
| P3 | Old version numbers in the patch overview | Corrected |

This cycle replaces two earlier decisions. The speakers are now on, because the owner reports that they work on this same tablet
with the same limiters, and the power profile driver is back, because GNOME's slider needs it.

## Cycle 5: installation

An eleventh reviewer read the installer and the boot image updates on 2026-12-25, and ran the partitioning part with the real
`sfdisk` on image files, with 512 and 4096 byte sectors. Every existing partition stayed as it was. No P0.

| Sev | Finding | Resolution |
|---|---|---|
| P1 | If only the last unmounting failed, the finished system was removed again | Nothing is removed once it is complete. Partitions in use are never removed. Unit tests for a failure at every step |
| P1 | "Previous boot image" could be one that never started, after two updates without a restart or a repair from the stick | A copy is made only after a good start, and only that one is in the menu. A VM case breaks the current image |
| P1 | The text said the project never changes the TPM. In an installed system systemd does, a little | Said plainly (R1). Kept on, because Omarchy has it on and the owner asked for the same |
| P2 | Closing the window, or Ctrl+C twice, left half-made partitions, and the next run told the user to shrink Windows more | Handled, and leftovers are named. VM case for the second |
| P2 | Closing the cover could put the tablet to sleep while it installs | Prevented |
| P2 | A damaged boot partition stopped the start in a shell nobody can enter | It starts without it |
| P3 | After a kernel update the kept image has no matching modules | Documented in [ROLLBACK.md](ROLLBACK.md) |
| P3 | A user name like `games` failed after the whole copy; an old boot entry counted as the new one; a mouse's battery counted as the tablet's; a passphrase with accents could be set but not typed at the start; a disk of exactly 32 GB was erased and then refused | Fixed |
| P3 | Repair steps did not bring back a missing loader or entry | Added to [RECOVERY.md](../RECOVERY.md) |

## Cycle 6: is anything of Omarchy's missing?

A twelfth reviewer compared the whole repository with Omarchy's on 2026-12-25, and every kernel setting was compared with
Omarchy's configuration. Nothing had been ported wrongly. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | Network folders could keep the tablet from sleeping, encryption had no settings for an SSD, the clock was not set when a network came up | Taken from Omarchy |
| P2 | Drivers for many USB devices had been left out with those for built-in parts | Back in |
| P2 | The UEFI clock driver had been left out. Seen because the virtual machine showed the wrong day. The tablet has a second clock, whose driver was there | Back in, required by the build and checked in the virtual machine |
| P2 | An update in the moment the system keeps its working boot image made that fail, and could have kept an image that never started. Found by the installation test | Only one of them runs at a time, and it is checked again just before the copy. Two unit tests |
| P2 | Omarchy published a fix for Wi-Fi 7 stalls while this was being checked | Taken, at omarchy-pkgs `d0ed8017` |
| P3 | The sound service could start before the amplifiers, and the wait that was meant to prevent it looked for a wrong name | Fixed, with a test |
| P3 | `sched_ext` is not available | Left out, see [OMARCHY.md](OMARCHY.md#left-out) |

The installation tests had faults of their own, found when they first ran: they typed before the shell or the passphrase
prompt was listening, used a command Arch does not install, and two machines at once needed more memory than there was.

## Cycle 7: comparison with what Omarchy ships

On 2026-12-26 the built files were compared with Omarchy's published packages, stable and edge, instead of comparing sources
by reading. All 782 patches are the same bytes in the same order. A tree patched separately differs from ours in 10 of 96,201 files,
all of them changed on purpose. The firmware files are the same bytes. The device tree differs only in the CPU slow-down at 95 °C and
the unused USB controller. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | Leaving drivers out had also dropped about 70 for USB devices, although the text said that these stay, and general settings such as readable crash screens | Omarchy's whole configuration is used. The build fails if anything of it is lost |
| P2 | The hardware clock was never corrected, so after an installation on the whole disk it would slowly drift | Same cause, fixed with it, and required by the policy |
| P2 | Drivers for USB Wi-Fi sticks were there, but not their firmware. They are the way out if the built-in Wi-Fi fails | Added |
| P3 | An installed system started the audio processor later than Omarchy does | Started in the start-up image, as in Omarchy. Unit test, VM check |
| P2 | On an ARM computer, Ubuntu's `makepkg` settings gave packages of a format that the image step does not take | One settings file on every computer |
| P3 | The base system's address over HTTPS has a certificate for another name, so the download failed | Plain address. The signature is checked, as before |
| P3 | The safety audit said that direct access to I2C, SPI and memory was compiled out. It is there for the administrator, as in Omarchy | Corrected |

## Cycle 8: what had been left out on purpose

On 2026-12-26 the owner asked for an audit of how Omarchy had been taken out, and for nothing to be left out that works there. It
showed that parts had been picked out of Omarchy, instead of taking all of it and removing the desktop. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | Working parts were missing, among them snapshots before updates, printing, most fonts, signed drivers and `sched_ext`, and the documents called some of them optional | Back in. [OMARCHY.md](OMARCHY.md) says what happened to each part, and a list of all 1,272 files and 194 packages is checked by a program |
| P2 | An installed system went to sleep after 15 minutes without use, on the charger and at the login screen too. This is GNOME's own setting; Omarchy never does it. Found because a slow installation test stopped | Off, as in Omarchy. Image and virtual machine checks |
| P2 | A snapshot made while `pacman` ran contained its lock, so the restored system could not install anything | The lock is removed when it is put back. Unit test, virtual machine check |
| P3 | In a started snapshot one service failed, because it wanted to use the SSD's mount options for a system that runs in memory | Off in a snapshot's menu entry |
| P3 | Folders with a Btrfs subvolume of their own stay behind when a snapshot is put back | It says which |
| P3 | The build stopped on a computer without `hexdump` | In the list of tools |

## Cycle 9: the first build on an ARM computer

On 2026-12-26 the owner built everything on an ARM virtual machine. The `live` case failed there at first and passed when it was repeated alone with
the changed test. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | `proot` 5.5.0 for ARM64 does not know the call `faccessat2`, so programs looked at the outer system's files and the signing keys could not be set up | [`tools/proot-arm64.patch`](../tools/proot-arm64.patch), and a check that names the problem |
| P3 | 206 of 207 tests of `power-profiles-daemon` timed out in `proot`, wrongly put down to emulation before | They need D-Bus and are not run there. Run once on emulated ARM64 outside it |
| P3 | Time limits inside the test machines did not follow `VM_SPEED`, a missing desktop was reported without a reason, and systemd's limit of 90 seconds for GNOME Shell could end the desktop on a slow machine | Limits follow it, a report and a picture of the screen are kept, and the test machines get a longer limit. That limit is not proven to be the cause: with one core and the normal limit the case passed here |

## Cycle 10: the first starts on the tablet

On 2026-12-27 the owner started two images on the tablet, without installing. [COMPATIBILITY.md](COMPATIBILITY.md) has the results.

| Sev | Finding | Resolution |
|---|---|---|
| P1 | Safe mode and "show every boot message" ended in a black screen: the drivers they left out are needed for the screen | Only the SSD's driver is left out now. Seen working on the tablet |
| P2 | No cameras in the live system: a driver that switches their power came after the kernel had stopped waiting | In the start-up image, with a check that finds any other such driver. Seen working on the tablet |
| P2 | Three of Omarchy's Chromium switches for video had been taken for looks | Added, with a unit test. Not in an image yet |
| P3 | The health check took the pen's battery for the tablet's | Told apart |
| Decision | The speakers were too quiet with the kernel's extra limit of -18 dB | Lifted to Omarchy's level at the owner's request, see R2 in the [risk register](RISK-REGISTER.md). Heard on the tablet: "seem ok" |
| P3 | The speakers stopped once when a microphone test started | Not seen again, cause unknown. [KNOWN-ISSUES.md](KNOWN-ISSUES.md) says what to do if it returns |

## Cycle 11: Omarchy's fixes up to 2027-01-01, and scrolling

On 2027-01-01 the owner asked for Omarchy's newest fixes and for its scrolling speed. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | Omarchy keeps its login screen away from the sound hardware with a rule for system users. GNOME's login screen runs a sound server too, under a user that this rule does not name | A rule that names it as well. In a virtual machine the login screen had a sound server before and none after, and a normal user still has one |
| P3 | Scrolling was faster than in Omarchy, and GNOME ignores its own setting | A plug-in for the touchpad library. Measured with a pretend touchpad on the image's library: the same stroke scrolls 0.405 times as far, pointer and zooming are as before |
| P3 | Eight new kernel patches | Six act on other computers only, one of them by name on an HP's SSD. All apply, and the changed parts were compiled. The whole kernel, Mesa and the video driver were not built again yet |

## Cycle 12: the image against Omarchy

On 2027-01-01 the owner asked for an audit of the image against Omarchy. A finished image (support package 1-9) was opened, and a reviewer who did not
write the port read Omarchy's settings. Same as Omarchy: all 790 kernel patches, byte for byte and in order; the 8 firmware files, the sound and
Wi-Fi data by checksum; the sound, limiter and camera files; the start options. No P0 or P1.

| Sev | Finding | Resolution |
|---|---|---|
| P2 | On the charger a closed cover neither slept nor locked. Omarchy's file leaves the lock to its desktop | systemd asks GNOME to lock. In a virtual machine with a pretend cover the screen locked and the machine stayed awake |
| P2 | Chromium scrolls much farther than other programs | Its own switch. The same stroke: about 9,000 pixels before, 1,300 after |
| P2 | The installer set the keyboard layout for the start only; the desktop had the US layout | It writes both. A first login then has the layout |
| P3 | Key repeat, middle-click paste, beep, SSH agent, Chromium's first start, graphics cache, East Asian letter shapes | Omarchy's values |
| P3 | Omarchy's font rules without its Latin fonts show English in an Arabic font | Found by a test before release. Only the rules for Chinese, Japanese and Korean are used |
| P3 | The list of Omarchy's files left out folders that hold such settings | Read for this audit and named in `OMARCHY.md` |
