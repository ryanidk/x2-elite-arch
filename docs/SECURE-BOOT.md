# Secure Boot

The boot files are not signed, so UEFI refuses them while Secure Boot is on. This is expected.

This project never changes Secure Boot, its keys or BitLocker's settings. (An installed system uses the TPM a little, see R1
in the [risk register](RISK-REGISTER.md).) If you turn Secure Boot off, you do it in the
UEFI settings (hold Volume Up while pressing the power button, then Security), and you should know this first:

- Windows will probably ask for the BitLocker recovery key when it starts while Secure Boot is off. Save the key and
  test that you can read it (see [INSTALL.md](../INSTALL.md)). Microsoft recommends suspending BitLocker before such a change; it resumes by itself after
  the next start of Windows. That is a Windows setting and your decision.
- The tablet shows an unlocked padlock at start-up while it is off.
- Without it, any system on a USB stick can start. Turn it back on when you are done.

## Signing with your own key

Possible in principle, not done and not tested. It needs your key in the UEFI database, and the 12th Edition's settings
may offer only Microsoft's keys. A signed shim is the other route. The kernel modules are unsigned, and with
Secure Boot on the kernel would refuse them, so the system would not start until they are signed too. Omarchy has postponed the same work.
