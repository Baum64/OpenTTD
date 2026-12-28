/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file test_hotkeys.cpp Tests for the configuration of hotkeys. */

#include "../stdafx.h"

#include "../3rdparty/catch2/catch.hpp"

#include "../core/format.hpp"
#include "../gfx_type.h"
#include "../hotkeys_gui.h"

#include "../safeguards.h"

TEST_CASE("Hotkeys - all have a name")
{
	REQUIRE(!GetHotkeyLists().empty());
	for (const HotkeyList *list : GetHotkeyLists()) {
		CAPTURE(list->GetIniGroup());
		CHECK(GetHotkeyGroupName(*list) != INVALID_STRING_ID);
		for (const Hotkey &hotkey : list->GetItems()) {
			CAPTURE(hotkey.name);
			CHECK(GetHotkeyName(*list, hotkey) != INVALID_STRING_ID);
		}
	}
}

TEST_CASE("Hotkeys - defaults are configurable and free of conflicts")
{
	for (const HotkeyList *list_a : GetHotkeyLists()) {
		for (const Hotkey &a : list_a->GetItems()) {
			for (uint16_t keycode : a.default_keycodes) CHECK(IsConfigurableKeycode(keycode));

			for (const HotkeyList *list_b : GetHotkeyLists()) {
				for (const Hotkey &b : list_b->GetItems()) {
					CAPTURE(list_a->GetIniGroup(), a.name, list_b->GetIniGroup(), b.name);
					CHECK(GetHotkeyOverlap(*list_a, a, *list_b, b) != HotkeyOverlap::Conflict);
				}
			}
		}
	}
}

TEST_CASE("Hotkeys - assigning keys")
{
	Hotkey hotkey({'5', 'A' | WKC_GLOBAL_HOTKEY}, "test", 0);

	SECTION("Replacing keeps the hotkey global") {
		hotkey.AssignKey('H', true);
		CHECK(hotkey.keycodes == std::set<uint16_t>{'H' | WKC_GLOBAL_HOTKEY});
	}

	SECTION("Adding a key that is already there changes nothing") {
		hotkey.AssignKey('5', false);
		hotkey.AssignKey('A', false);
		CHECK(hotkey.keycodes == hotkey.default_keycodes);
	}

	SECTION("A cleared hotkey becomes global again") {
		hotkey.keycodes.clear();
		hotkey.AssignKey('H', false);
		CHECK(hotkey.IsGlobal());
	}

	SECTION("Reset") {
		hotkey.AssignKey('H' | WKC_CTRL, false);
		CHECK(hotkey.keycodes.size() == 3);
		hotkey.ResetToDefault();
		CHECK(hotkey.keycodes == std::set<uint16_t>{'5', 'A' | WKC_GLOBAL_HOTKEY});
	}
}

TEST_CASE("Hotkeys - configurable keys")
{
	CHECK(IsConfigurableKeycode('A' | WKC_CTRL));
	CHECK(IsConfigurableKeycode(WKC_F5 | WKC_SHIFT));
	CHECK(IsConfigurableKeycode(WKC_PERIOD));
	CHECK_FALSE(IsConfigurableKeycode(WKC_TAB));
	CHECK_FALSE(IsConfigurableKeycode(WKC_LEFT));
	CHECK_FALSE(IsConfigurableKeycode(WKC_SHIFT));
	CHECK_FALSE(IsConfigurableKeycode(0));
}

TEST_CASE("Hotkeys - finding hotkeys")
{
	/* The names are used for the tooltips of the transparency toolbar. */
	for (std::string_view name : {"signs", "trees", "houses", "industries", "buildings", "bridges", "structures", "catenary"}) {
		CAPTURE(name);
		CHECK(FindHotkeys("global", {fmt::format("transparency_{}", name), fmt::format("invisibility_{}", name)}).size() == 2);
	}
	CHECK(FindHotkeys("global", {"transparency_loading"}).size() == 1);
	CHECK(FindHotkeys("global", {"does_not_exist"}).empty());
	CHECK(FindHotkeys(nullptr, {0}).empty());
}
