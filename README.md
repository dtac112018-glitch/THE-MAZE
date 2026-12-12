# HORROR MAZE (KERNEL PANIC EDITION)
👻 Experimental 3D horror maze game for Linux

## ⚠️ CRITICAL WARNING ⚠️
THIS PROGRAM CAN TRIGGER A **REAL LINUX KERNEL PANIC** WHEN REACHING THE FINAL STAGE!
- ❌ **DO NOT RUN ON YOUR MAIN DAILY COMPUTER WITH IMPORTANT FILES**
- ✅ **USE A DISPOSABLE TEST DEVICE OR VIRTUAL MACHINE**
- Kernel panic may cause loss of unsaved data and filesystem corruption
- Btrfs snapshots CANNOT GUARANTEE 100% DATA SAFETY
- **KNOWN ISSUE: BAZZITE AND OTHER SECURITY‑HARDENED DISTROS MAY BLOCK THE SYSRQ COMMAND, SO THE KERNEL PANIC MIGHT NOT TRIGGER!**
- THIS PROJECT IS FOR EXPERIMENTAL & ENTERTAINMENT PURPOSES ONLY
- YOU ARE FULLY RESPONSIBLE FOR ANY DAMAGE OR DATA LOSS!

## 🎮 GAME FEATURES
✅ Progressive difficulty: Easy → Medium → Horror stage
✅ 3D perspective wall posters (color → grey → disappear)
✅ Minimap on top left corner
✅ Arrow keys control (Up/Down move, Left/Right turn)
✅ Jumpscare + instant kernel panic (IF SYSRQ IS FULLY ENABLED)

## 🛠️ REQUIREMENTS
- Linux System
- KDE Plasma Desktop
- Python3
- Kernel SysRq FULLY enabled (`sudo sysctl -w kernel.sysrq=1`)

## 📥 INSTALLATION (COPY & PASTE THESE COMMANDS!)
```bash
git clone https://github.com/YOUR_USERNAME/horror-maze-kernel-panic.git
cd horror-maze-kernel-panic
python3 maze_tk.py
