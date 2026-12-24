# Secure Boot

The boot files are not signed, so UEFI refuses them while Secure Boot is on. This is expected.

This project never changes Secure Boot, its keys, BitLocker or the TPM. If you turn Secure Boot off, you do it in the
UEFI settings (hold Volume Up while pressing the power button, then Security), and you should know this first:

- Windows may ask for the BitLocker recovery key at its next start. Save the key and test that you can read it.
- The tablet shows an unlocked padlock at start-up while it is off.
- Without it, any system on a USB stick can start. Turn it back on when you are done.

## Signing with your own key

Possible in principle, not done and not tested. It needs your key in the UEFI database, and the 12th Edition's settings
may offer only Microsoft's keys. A signed shim is the other route. Modules are unsigned, so kernel lockdown would also
need signing. Omarchy has postponed the same work.
