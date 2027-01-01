# emu-gba: GBA.emu with Memory Search

Android build overlay for upstream GBA.emu, pinned to commit `1c12fac5ce49badaadff2e2f210dcc30b89f4943`.

Features: EWRAM (256 KiB) and IWRAM (32 KiB) scans; 8/16/32-bit little-endian values; exact-value and unknown initial scans; changed/unchanged/increased/decreased filters; edit a found value; freeze or unfreeze an address; release all freezes. The results view shows up to 256 matches. ROM, BIOS, I/O registers, graphics memory, and cartridge save memory are not scanned.

The workflow tests the overlay, applies the patch scripts to a clean upstream checkout, builds the Android APK, and uploads the artifact named `GBA-emu-Android`.

Build correction: the search-value width identifier is named `gbaMemoryValueWidth` to avoid the upstream `gbaWidth` macro.
