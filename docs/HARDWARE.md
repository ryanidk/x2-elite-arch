# Hardware identification

## Known units

From turbineBMW/omarchy-hardware-reports (pull request refs, not merged to its main branch). All [V] as read
from the report files.

| Report | CPU | Panel (EDID) | SKU | UEFI |
|---|---|---|---|---|
| 60d9e07d (PR 89) | Snapdragon X2 Elite | SDC423A, OLED | Surface_Pro_13in_12th_Ed_Snapdragon_2076 | 8.5140.155 |
| 191a6471 (PR 87) | Snapdragon X2 Elite | SDC423A, OLED | Surface_Pro_for_Business_13in_12th_Ed_Snapdragon_2085 | 8.5140.155 |
| 18e69f34 (PR 69) | Snapdragon X2 Plus | LGD07CF, LCD | Surface_Pro_13in_12th_Ed_Snapdragon_2076 | 7.4560.155 |
| 01f88b8d (PR 95) | Snapdragon X2 Plus | LGD07CF, LCD | Surface_Pro_13in_12th_Ed_Snapdragon_2076 | 8.5140.155 |

The SKU does not identify the CPU or panel: 2076 covers both.

## The target unit

Reported by its owner, not measured by this project: SKU `Surface_Pro_13in_12th_Ed_Snapdragon_2076`, panel `SDC423A`
(OLED), Snapdragon X2 Elite, UEFI **8.5140.155**, the same as report 60d9e07d. Until 2026-12-24 it had 6.4600.155, and was
updated through Windows. Omarchy, installed on it with 8.5140.155, is reported to work completely.

## Board facts

| Item | Value | Label |
|---|---|---|
| SoC | Mahua; X2E-78-100 for X2 Elite | [V] DTS |
| Compatible (OLED) | `microsoft,surface-pro-12th-edition`, `qcom,mahua` | [V] |
| Compatible (LCD) | `microsoft,surface-pro-12th-edition-lcd`, then the OLED string | [V] |
| Panel | 2880x1920 at 120 Hz, eDP, 4 lanes | [U] |
| OLED brightness | DisplayPort AUX, no backlight node | [V] DTS |
| LCD brightness | PWM: PMK8850 channel 0, GPIO5; enable on TLMM 18 | [V] DTS, from DSDT |
| Storage | NVMe on `pcie5` | [V] DTS |
| Wi-Fi | WCN7850 (17cb:1107) on `pcie4` | [V] |
| USB-C | Two ports, `usb_0` and `usb_1`. No USB-A port | [V] DTS |
| USB-C control, battery path | SOCCP, started by UEFI before Linux | [V] source comments |
| Keyboard cover | Surface Aggregator (SAM) on `uart22`, not USB | [V] DTS |
| Touch | HID over I2C, address 0x16 on `i2c8`; ELAN 04f3:4504 | [V]/[U] |
| Clock, battery, charger | SAM | [V] |
| Speakers | Two WSA8845 on SoundWire `swr0` | [V] DTS |
| Fan | Yes, SAM-controlled | [V] patch 2778 |
| TPM | Microsoft Pluton in SPSS | [U] |

## Conditions for refusing to proceed

Detection must fail closed when: the EDID is missing, truncated or has a bad checksum; the panel ID is not one of
SDC423A, SDC4241 or LGD07CF; more than one internal panel appears; or the vendor or SKU is another one. There is no OLED
default. `surface-x2-detect` implements this, and `surface-x2-check` also compares the panel with the device tree in use.

## Read-only diagnostic for your tablet

Run in Windows PowerShell. No administrator rights are needed. It changes nothing and does not read serial
numbers or recovery keys.

```powershell
$cs = Get-CimInstance Win32_ComputerSystem
[pscustomobject]@{
  Product    = $cs.Model
  SKU        = $cs.SystemSKUNumber
  CPU        = (Get-CimInstance Win32_Processor).Name
  UEFI       = (Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion
  Panels     = (Get-PnpDevice -Class Monitor -PresentOnly | ForEach-Object { $_.InstanceId.Split('\')[1] }) -join ', '
  SecureBoot = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State').UEFISecureBootEnabled
  BitLocker  = (New-Object -ComObject Shell.Application).NameSpace('C:').Self.ExtendedProperty('System.Volume.BitLockerProtection')
} | Format-List
```

Disconnect external displays first so that only the internal panel is listed. For `BitLocker`, 1 means on and
2 means off; other values mean a transition or an unknown state. The command has not been tested on this model.
