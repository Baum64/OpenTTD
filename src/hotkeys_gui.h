/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file hotkeys_gui.h Functions related to the hotkeys window. */

#ifndef HOTKEYS_GUI_H
#define HOTKEYS_GUI_H

#include "hotkeys.h"
#include "strings_type.h"

/** How two hotkeys that use the same key relate to each other. */
enum class HotkeyOverlap : uint8_t {
	None, ///< The hotkeys never compete for a key.
	Shared, ///< Both use the same key, but the one belonging to an open window takes precedence.
	Conflict, ///< Both use the same key at the same time, so one of them cannot be reached.
};

StringID GetHotkeyGroupName(const HotkeyList &list);
StringID GetHotkeyName(const HotkeyList &list, const Hotkey &hotkey);
HotkeyOverlap GetHotkeyOverlap(const HotkeyList &list_a, const Hotkey &a, const HotkeyList &list_b, const Hotkey &b);

std::string GetHotkeysTooltip(std::span<const HotkeyRef> hotkeys);

void ShowHotkeysWindow();
bool HandleHotkeyCapture(uint keycode, char32_t key);

#endif /* HOTKEYS_GUI_H */
