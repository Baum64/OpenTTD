/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file hotkeys_gui.cpp The GUI for configuring hotkeys. */

#include "stdafx.h"
#include "hotkeys_gui.h"
#include "gfx_func.h"
#include "openttd.h"
#include "palette_func.h"
#include "querystring_gui.h"
#include "string_func.h"
#include "stringfilter_type.h"
#include "strings_func.h"
#include "textbuf_gui.h"
#include "window_func.h"
#include "window_gui.h"

#include "widgets/hotkeys_widget.h"

#include "table/strings.h"

#include "safeguards.h"

/** When the hotkeys of a group can be used. */
enum class HotkeyReach : uint8_t {
	Always, ///< The keys always work.
	Window, ///< The keys work while the window is open, except for global keys which always work.
	BuildToolbar, ///< Like Window, but the window may be opened together with the terraform toolbar.
	Terraform, ///< Like Window, for the terraform toolbar itself.
};

/** Information about a group of hotkeys. */
struct HotkeyGroupInfo {
	std::string_view ini_group; ///< Name of the group in the configuration file.
	StringID name; ///< Name to show to the user.
	bool in_game; ///< Whether the hotkeys are available while playing.
	bool in_editor; ///< Whether the hotkeys are available in the scenario editor.
	HotkeyReach reach; ///< When the hotkeys can be used.
};

/** Information about a single hotkey. */
struct HotkeyActionInfo {
	std::string_view ini_group; ///< Group this name is for, or empty if it is for all groups.
	std::string_view ini_name; ///< Name of the hotkey in the configuration file.
	StringID name; ///< Name to show to the user.
};

#include "table/hotkey_names.h"

/**
 * Find the information about a group of hotkeys.
 * @param list The list of hotkeys.
 * @return Iterator to the information, or the end of #_hotkey_groups if there is none.
 */
static auto FindHotkeyGroup(const HotkeyList &list)
{
	return std::ranges::find(_hotkey_groups, list.GetIniGroup(), &HotkeyGroupInfo::ini_group);
}

/**
 * Get the name of a group of hotkeys.
 * @param list The list of hotkeys.
 * @return The name, or #INVALID_STRING_ID if the group is not known.
 */
StringID GetHotkeyGroupName(const HotkeyList &list)
{
	auto it = FindHotkeyGroup(list);
	return it == std::end(_hotkey_groups) ? INVALID_STRING_ID : it->name;
}

/**
 * Get the name of a hotkey.
 * @param list The list the hotkey is in.
 * @param hotkey The hotkey.
 * @return The name, or #INVALID_STRING_ID if the hotkey is not known.
 */
StringID GetHotkeyName(const HotkeyList &list, const Hotkey &hotkey)
{
	/* Names for a specific group come first in the table. */
	for (const HotkeyActionInfo &info : _hotkey_actions) {
		if (info.ini_name == hotkey.name && (info.ini_group.empty() || info.ini_group == list.GetIniGroup())) return info.name;
	}
	return INVALID_STRING_ID;
}

/**
 * Determine whether two hotkeys use the same key, and what that means.
 * @param list_a The list the first hotkey is in.
 * @param a The first hotkey.
 * @param list_b The list the second hotkey is in.
 * @param b The second hotkey.
 * @return How the hotkeys relate to each other.
 */
HotkeyOverlap GetHotkeyOverlap(const HotkeyList &list_a, const Hotkey &a, const HotkeyList &list_b, const Hotkey &b)
{
	if (&a == &b) return HotkeyOverlap::None;

	auto info_a = FindHotkeyGroup(list_a);
	auto info_b = FindHotkeyGroup(list_b);
	if (info_a == std::end(_hotkey_groups) || info_b == std::end(_hotkey_groups)) return HotkeyOverlap::None;
	if (!(info_a->in_game && info_b->in_game) && !(info_a->in_editor && info_b->in_editor)) return HotkeyOverlap::None;

	/* These two share a key by design. */
	auto is_close_message = [](const Hotkey &hotkey) { return hotkey.name == "close_news" || hotkey.name == "close_error"; };
	if (is_close_message(a) && is_close_message(b)) return HotkeyOverlap::None;

	bool open_together = (info_a->reach == HotkeyReach::BuildToolbar && info_b->reach == HotkeyReach::Terraform) ||
			(info_a->reach == HotkeyReach::Terraform && info_b->reach == HotkeyReach::BuildToolbar);

	HotkeyOverlap result = HotkeyOverlap::None;
	for (uint16_t key_a : a.keycodes) {
		for (uint16_t key_b : b.keycodes) {
			if (((key_a ^ key_b) & ~WKC_GLOBAL_HOTKEY) != 0) continue;

			bool always_a = info_a->reach == HotkeyReach::Always || (key_a & WKC_GLOBAL_HOTKEY) != 0;
			bool always_b = info_b->reach == HotkeyReach::Always || (key_b & WKC_GLOBAL_HOTKEY) != 0;
			if (&list_a == &list_b || (always_a && always_b)) return HotkeyOverlap::Conflict;
			if (always_a || always_b || open_together) result = HotkeyOverlap::Shared;
		}
	}
	return result;
}

/**
 * Get the text for a key as it is written on the keyboard.
 * @param keycode The keycode, optionally with modifiers.
 * @return The text.
 */
static std::string GetKeycodeText(uint16_t keycode)
{
	std::string text;
	if (keycode & WKC_CTRL) text += GetString(STR_HOTKEY_KEY_CTRL) + "+";
	if (keycode & WKC_ALT) text += GetString(STR_HOTKEY_KEY_ALT) + "+";
	if (keycode & WKC_SHIFT) text += GetString(STR_HOTKEY_KEY_SHIFT) + "+";
	if (keycode & WKC_META) text += GetString(STR_HOTKEY_KEY_META) + "+";
	keycode &= ~WKC_SPECIAL_KEYS;

	if (keycode >= WKC_F1 && keycode <= WKC_F12) return text + fmt::format("F{}", keycode - WKC_F1 + 1);
	for (const auto &[key, name] : _hotkey_key_names) {
		if (key == keycode) return text + GetString(name);
	}
	for (const auto &[key, symbol] : _hotkey_key_symbols) {
		if (key == keycode) return text.append(symbol);
	}
	if (keycode > ' ' && keycode < 0x7F) text += static_cast<char>(keycode);
	return text;
}

/**
 * Add an item to a comma separated text.
 * @param[in,out] text The text to extend.
 * @param item The item to add.
 */
static void AppendListItem(std::string &text, std::string_view item)
{
	if (!text.empty()) text += ", ";
	text += item;
}

/**
 * Get the text to add to the tooltip of a widget, to tell which keys do the same.
 * @param hotkeys The hotkeys that belong to the widget.
 * @return The text, or an empty string if there are no working keys.
 */
std::string GetHotkeysTooltip(std::span<const HotkeyRef> hotkeys)
{
	std::string text;
	for (const HotkeyRef &ref : hotkeys) {
		std::string keys;
		for (uint16_t keycode : ref.hotkey->keycodes) {
			if (!IsWasdScrollingKey(keycode & ~WKC_GLOBAL_HOTKEY)) AppendListItem(keys, GetKeycodeText(keycode));
		}
		if (keys.empty()) continue;
		if (hotkeys.size() == 1) return GetString(STR_HOTKEYS_TOOLTIP_KEY, keys);

		/* The widget has several functions, so tell which key is for which. */
		StringID name = GetHotkeyName(*ref.list, *ref.hotkey);
		if (!text.empty()) text += "\n";
		text += GetString(STR_HOTKEYS_TOOLTIP_NAMED_KEY, keys, name == INVALID_STRING_ID ? ref.hotkey->name : GetString(name));
	}
	return text;
}

/** Window to view and change the hotkeys. */
struct HotkeysWindow : Window {
	/** What to do with the next key that is pressed. */
	enum class Capture : uint8_t {
		None, ///< Nothing, keys work as usual.
		Replace, ///< Replace the keys of the selected hotkey.
		Add, ///< Add the key to the selected hotkey.
	};

	/** A row in the list. */
	struct Row {
		HotkeyList *list; ///< The list of hotkeys.
		Hotkey *hotkey; ///< The hotkey, or \c nullptr for the title of the list.
	};

	static constexpr uint MAX_FILTER_LENGTH = 32; ///< Maximum length of the filter, in characters.
	static constexpr uint INFO_LINES = 5; ///< Number of text lines to reserve for the details.

	QueryString filter_editbox; ///< Filter editbox.
	StringFilter string_filter{}; ///< Filter for the names and keys of the hotkeys.
	std::vector<HotkeyList *> lists{}; ///< All lists, in the order to show them.
	std::vector<Row> rows{}; ///< The rows to show.
	Row selected{}; ///< The selected hotkey.
	Capture capture = Capture::None; ///< What to do with the next key.
	bool unsupported_key = false; ///< Whether the last key pressed cannot be assigned.
	bool conflicts_only = false; ///< Whether to only show hotkeys with a conflict.
	Scrollbar *vscroll = nullptr; ///< Scrollbar of the list.

	HotkeysWindow(WindowDesc &desc, WindowNumber window_number) : Window(desc), filter_editbox(MAX_FILTER_LENGTH * MAX_CHAR_LENGTH, MAX_FILTER_LENGTH)
	{
		auto all_lists = GetHotkeyLists();
		this->lists.assign(all_lists.begin(), all_lists.end());
		std::ranges::stable_sort(this->lists, {}, [](const HotkeyList *list) { return FindHotkeyGroup(*list) - std::begin(_hotkey_groups); });

		this->CreateNestedTree();
		this->vscroll = this->GetScrollbar(WID_HK_SCROLLBAR);
		this->FinishInitNested(window_number);

		this->querystrings[WID_HK_FILTER] = &this->filter_editbox;
		this->filter_editbox.cancel_button = QueryString::ACTION_CLEAR;

		this->BuildRows();
	}

	/**
	 * Get the name of a group of hotkeys.
	 * @param list The list of hotkeys.
	 * @return The name.
	 */
	static std::string GetGroupText(const HotkeyList &list)
	{
		StringID name = GetHotkeyGroupName(list);
		return name == INVALID_STRING_ID ? std::string{list.GetIniGroup()} : GetString(name);
	}

	/**
	 * Get the name of a hotkey.
	 * @param row The row of the hotkey.
	 * @return The name.
	 */
	static std::string GetNameText(const Row &row)
	{
		StringID name = GetHotkeyName(*row.list, *row.hotkey);
		return name == INVALID_STRING_ID ? row.hotkey->name : GetString(name);
	}

	/**
	 * Get the keys of a hotkey.
	 * @param hotkey The hotkey.
	 * @param global_only Whether to only include keys that work without their window being open.
	 * @return The keys, separated by commas.
	 */
	static std::string GetKeysText(const Hotkey &hotkey, bool global_only = false)
	{
		std::string text;
		for (uint16_t keycode : hotkey.keycodes) {
			if (!global_only || (keycode & WKC_GLOBAL_HOTKEY) != 0) AppendListItem(text, GetKeycodeText(keycode));
		}
		return text;
	}

	/**
	 * Get the other hotkeys that use one of the keys of a hotkey.
	 * @param row The row of the hotkey.
	 * @param overlap The kind of overlap to look for.
	 * @return Names of the hotkeys, separated by commas.
	 */
	std::string GetOverlapText(const Row &row, HotkeyOverlap overlap) const
	{
		std::string text;
		for (HotkeyList *list : this->lists) {
			for (Hotkey &hotkey : list->GetItems()) {
				if (GetHotkeyOverlap(*row.list, *row.hotkey, *list, hotkey) != overlap) continue;
				AppendListItem(text, fmt::format("{} ({})", GetNameText({list, &hotkey}), GetGroupText(*list)));
			}
		}
		return text;
	}

	/**
	 * Check whether scrolling with W, A, S and D prevents a hotkey from working.
	 * @param hotkey The hotkey.
	 * @return True iff at least one of the keys is blocked.
	 */
	static bool IsBlocked(const Hotkey &hotkey)
	{
		return std::ranges::any_of(hotkey.keycodes, [](uint16_t keycode) { return IsWasdScrollingKey(keycode & ~WKC_GLOBAL_HOTKEY); });
	}

	/**
	 * Check whether at least one of the keys of a hotkey does not work as expected.
	 * @param row The row of the hotkey.
	 * @return True iff there is a problem.
	 */
	bool HasConflict(const Row &row) const
	{
		if (IsBlocked(*row.hotkey)) return true;
		return std::ranges::any_of(this->lists, [&row](const HotkeyList *list) {
			return std::ranges::any_of(list->GetItems(), [&row, list](const Hotkey &hotkey) {
				return GetHotkeyOverlap(*row.list, *row.hotkey, *list, hotkey) == HotkeyOverlap::Conflict;
			});
		});
	}

	/** Determine which rows to show. */
	void BuildRows()
	{
		this->rows.clear();
		for (HotkeyList *list : this->lists) {
			std::string group = GetGroupText(*list);
			bool has_title = false;
			for (Hotkey &hotkey : list->GetItems()) {
				Row row{list, &hotkey};

				this->string_filter.ResetState();
				this->string_filter.AddLine(group);
				this->string_filter.AddLine(GetNameText(row));
				this->string_filter.AddLine(GetKeysText(hotkey));
				if (!this->string_filter.GetState()) continue;
				/* Keep the selected hotkey, so it does not vanish the moment its conflict is solved. */
				if (this->conflicts_only && &hotkey != this->selected.hotkey && !this->HasConflict(row)) continue;

				if (!has_title) this->rows.emplace_back(list, nullptr);
				has_title = true;
				this->rows.push_back(row);
			}
		}
		this->vscroll->SetCount(this->rows.size());
		this->UpdateButtons();
		this->SetDirty();
	}

	/** Update the state of the buttons. */
	void UpdateButtons()
	{
		const Hotkey *hotkey = this->selected.hotkey;
		this->SetWidgetsDisabledState(hotkey == nullptr, WID_HK_CHANGE, WID_HK_ADD);
		this->SetWidgetDisabledState(WID_HK_CLEAR, hotkey == nullptr || hotkey->keycodes.empty());
		this->SetWidgetDisabledState(WID_HK_RESET, hotkey == nullptr || hotkey->keycodes == hotkey->default_keycodes);
		this->SetWidgetLoweredState(WID_HK_CHANGE, this->capture == Capture::Replace);
		this->SetWidgetLoweredState(WID_HK_ADD, this->capture == Capture::Add);
		this->SetWidgetLoweredState(WID_HK_CONFLICTS, this->conflicts_only);
	}

	/**
	 * Start or stop waiting for a key.
	 * @param capture What to do with the next key.
	 */
	void SetCapture(Capture capture)
	{
		this->capture = capture;
		this->unsupported_key = false;
		this->UpdateButtons();
		this->SetDirty();
	}

	/** Store the hotkeys after a change, and show the new state. */
	void OnHotkeysChanged()
	{
		if (_save_config) SaveHotkeysToConfig();
		this->SetCapture(Capture::None);
		this->BuildRows();
	}

	/**
	 * Handle a key while waiting for one.
	 * @param keycode The keycode, including modifiers.
	 * @param key The character of the key, if any.
	 * @return True iff the key must not be handled by anything else.
	 */
	bool OnCaptureKey(uint keycode, char32_t key)
	{
		if (this->capture == Capture::None) return false;

		if (keycode == WKC_ESC) {
			this->SetCapture(Capture::None);
		} else if (IsConfigurableKeycode(keycode)) {
			this->selected.hotkey->AssignKey(keycode, this->capture == Capture::Replace);
			this->OnHotkeysChanged();
		} else if ((keycode & ~WKC_SPECIAL_KEYS) != 0 || (key >= ' ' && key < 0xE000)) {
			/* Not just a modifier on its own. */
			this->unsupported_key = true;
			this->SetWidgetDirty(WID_HK_INFO);
		}
		return true;
	}

	/**
	 * Get the text for the details of the selected hotkey.
	 * @return The text.
	 */
	std::string GetInfoText() const
	{
		if (this->selected.hotkey == nullptr) return GetString(STR_HOTKEYS_HINT);

		if (this->capture != Capture::None) {
			std::string text = GetString(STR_HOTKEYS_PRESS_KEY, GetNameText(this->selected));
			if (this->unsupported_key) text += "\n" + GetString(STR_HOTKEYS_UNSUPPORTED);
			return text;
		}

		std::string text = GetString(STR_HOTKEYS_SELECTED, GetNameText(this->selected), GetGroupText(*this->selected.list));
		if (IsBlocked(*this->selected.hotkey)) text += "\n" + GetString(STR_HOTKEYS_BLOCKED_BY_WASD);
		if (std::string names = this->GetOverlapText(this->selected, HotkeyOverlap::Conflict); !names.empty()) text += "\n" + GetString(STR_HOTKEYS_CONFLICT_WITH, names);
		if (std::string names = this->GetOverlapText(this->selected, HotkeyOverlap::Shared); !names.empty()) text += "\n" + GetString(STR_HOTKEYS_SHARED_WITH, names);
		if (std::string keys = GetKeysText(*this->selected.hotkey, true); !keys.empty()) text += "\n" + GetString(STR_HOTKEYS_GLOBAL, keys);
		return text;
	}

	void DrawWidget(const Rect &r, WidgetID widget) const override
	{
		switch (widget) {
			case WID_HK_LIST: {
				Rect tr = r.Shrink(WidgetDimensions::scaled.framerect).WithHeight(this->resize.step_height);
				int text_offset = (this->resize.step_height - GetCharacterHeight(FontSize::Normal)) / 2;
				if (this->rows.empty()) {
					DrawString(tr.left, tr.right, tr.top + text_offset, STR_HOTKEYS_NONE);
					return;
				}

				bool rtl = _current_text_dir == TD_RTL;
				auto [first, last] = this->vscroll->GetVisibleRangeIterators(this->rows);
				for (auto it = first; it != last; ++it) {
					if (it->hotkey == nullptr) {
						DrawString(tr.left, tr.right, tr.top + text_offset, GetGroupText(*it->list), TextColour::White);
					} else {
						bool is_selected = it->hotkey == this->selected.hotkey;
						if (is_selected) GfxFillRect(tr, PC_BLACK);
						TextColour colour = this->HasConflict(*it) ? TextColour::Red : (is_selected ? TextColour::White : TextColour::Black);

						Rect name = tr.Indent(WidgetDimensions::scaled.hsep_indent, rtl);
						Rect keys = name.WithWidth(name.Width() * 2 / 5, !rtl);
						name = name.Indent(keys.Width() + WidgetDimensions::scaled.hsep_wide, !rtl);
						DrawString(name.left, name.right, tr.top + text_offset, GetNameText(*it), colour);
						DrawString(keys.left, keys.right, tr.top + text_offset, it->hotkey->keycodes.empty() ? GetString(STR_HOTKEYS_UNASSIGNED) : GetKeysText(*it->hotkey), colour);
					}
					tr = tr.Translate(0, this->resize.step_height);
				}
				break;
			}

			case WID_HK_INFO:
				DrawStringMultiLineWithClipping(r.left + WidgetDimensions::scaled.framerect.left, r.right - WidgetDimensions::scaled.framerect.right,
						r.top + WidgetDimensions::scaled.framerect.top, r.bottom - WidgetDimensions::scaled.framerect.bottom, this->GetInfoText());
				break;
		}
	}

	void UpdateWidgetSize(WidgetID widget, Dimension &size, const Dimension &padding, Dimension &fill, Dimension &resize) override
	{
		switch (widget) {
			case WID_HK_LIST:
				fill.height = resize.height = GetCharacterHeight(FontSize::Normal) + WidgetDimensions::scaled.vsep_normal;
				size.height = std::max(size.height, 8 * resize.height + padding.height);
				break;

			case WID_HK_INFO:
				size.height = INFO_LINES * GetCharacterHeight(FontSize::Normal) + WidgetDimensions::scaled.framerect.Vertical();
				break;
		}
	}

	void OnResize() override
	{
		this->vscroll->SetCapacityFromWidget(this, WID_HK_LIST, WidgetDimensions::scaled.framerect.Vertical());
	}

	void OnClick([[maybe_unused]] Point pt, WidgetID widget, int click_count) override
	{
		Capture old_capture = this->capture;
		if (old_capture != Capture::None) this->SetCapture(Capture::None);

		switch (widget) {
			case WID_HK_LIST: {
				auto it = this->vscroll->GetScrolledItemFromWidget(this->rows, pt.y, this, WID_HK_LIST, WidgetDimensions::scaled.framerect.top);
				if (it == this->rows.end() || it->hotkey == nullptr) return;

				bool same = it->hotkey == this->selected.hotkey;
				this->selected = *it;
				this->SetCapture(same && click_count > 1 ? Capture::Replace : Capture::None);
				break;
			}

			case WID_HK_CONFLICTS:
				this->conflicts_only = !this->conflicts_only;
				this->BuildRows();
				break;

			case WID_HK_CHANGE:
				if (old_capture != Capture::Replace) this->SetCapture(Capture::Replace);
				break;

			case WID_HK_ADD:
				if (old_capture != Capture::Add) this->SetCapture(Capture::Add);
				break;

			case WID_HK_CLEAR:
				this->selected.hotkey->keycodes.clear();
				this->OnHotkeysChanged();
				break;

			case WID_HK_RESET:
				this->selected.hotkey->ResetToDefault();
				this->OnHotkeysChanged();
				break;

			case WID_HK_RESET_ALL:
				ShowQuery(GetEncodedString(STR_HOTKEYS_CAPTION), GetEncodedString(STR_HOTKEYS_RESET_ALL_QUERY), this, ResetAllCallback);
				break;
		}
	}

	/**
	 * Callback for the question whether to reset all hotkeys.
	 * @param w The hotkeys window.
	 * @param confirmed Whether the user agreed.
	 */
	static void ResetAllCallback(Window *w, bool confirmed)
	{
		if (!confirmed) return;
		HotkeysWindow *window = static_cast<HotkeysWindow *>(w);
		for (HotkeyList *list : window->lists) {
			for (Hotkey &hotkey : list->GetItems()) hotkey.ResetToDefault();
		}
		window->OnHotkeysChanged();
	}

	void OnFocusLost(bool closing) override
	{
		if (!closing && this->capture != Capture::None) this->SetCapture(Capture::None);
		this->Window::OnFocusLost(closing);
	}

	void OnEditboxChanged(WidgetID widget) override
	{
		if (widget != WID_HK_FILTER) return;
		this->string_filter.SetFilterTerm(this->filter_editbox.text.GetText());
		this->BuildRows();
	}
};

/** Widgets of the hotkeys window. */
static constexpr std::initializer_list<NWidgetPart> _nested_hotkeys_widgets = {
	NWidget(NWID_HORIZONTAL),
		NWidget(WWT_CLOSEBOX, Colours::Mauve),
		NWidget(WWT_CAPTION, Colours::Mauve), SetStringTip(STR_HOTKEYS_CAPTION, STR_TOOLTIP_WINDOW_TITLE_DRAG_THIS),
		NWidget(WWT_SHADEBOX, Colours::Mauve),
		NWidget(WWT_DEFSIZEBOX, Colours::Mauve),
		NWidget(WWT_STICKYBOX, Colours::Mauve),
	EndContainer(),
	NWidget(NWID_HORIZONTAL),
		NWidget(WWT_PANEL, Colours::Mauve), SetFill(1, 1), SetResize(1, 0),
			NWidget(WWT_EDITBOX, Colours::Mauve, WID_HK_FILTER), SetMinimalSize(120, 0), SetFill(1, 0), SetResize(1, 0), SetPadding(2),
					SetStringTip(STR_LIST_FILTER_OSKTITLE, STR_LIST_FILTER_TOOLTIP),
		EndContainer(),
		NWidget(WWT_TEXTBTN, Colours::Mauve, WID_HK_CONFLICTS), SetStringTip(STR_HOTKEYS_CONFLICTS, STR_HOTKEYS_CONFLICTS_TOOLTIP),
	EndContainer(),
	NWidget(NWID_HORIZONTAL),
		NWidget(WWT_PANEL, Colours::Mauve, WID_HK_LIST), SetMinimalSize(360, 0), SetFill(1, 1), SetResize(1, 1), SetScrollbar(WID_HK_SCROLLBAR), SetToolTip(STR_HOTKEYS_LIST_TOOLTIP),
		EndContainer(),
		NWidget(NWID_VSCROLLBAR, Colours::Mauve, WID_HK_SCROLLBAR),
	EndContainer(),
	NWidget(WWT_PANEL, Colours::Mauve, WID_HK_INFO), SetFill(1, 0), SetResize(1, 0),
	EndContainer(),
	NWidget(NWID_HORIZONTAL),
		NWidget(NWID_HORIZONTAL, NWidContainerFlag::EqualSize),
			NWidget(WWT_TEXTBTN, Colours::Mauve, WID_HK_CHANGE), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_HOTKEYS_CHANGE, STR_HOTKEYS_CHANGE_TOOLTIP),
			NWidget(WWT_TEXTBTN, Colours::Mauve, WID_HK_ADD), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_HOTKEYS_ADD, STR_HOTKEYS_ADD_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Mauve, WID_HK_CLEAR), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_HOTKEYS_CLEAR, STR_HOTKEYS_CLEAR_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Mauve, WID_HK_RESET), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_HOTKEYS_RESET, STR_HOTKEYS_RESET_TOOLTIP),
			NWidget(WWT_PUSHTXTBTN, Colours::Mauve, WID_HK_RESET_ALL), SetFill(1, 0), SetResize(1, 0), SetStringTip(STR_HOTKEYS_RESET_ALL, STR_HOTKEYS_RESET_ALL_TOOLTIP),
		EndContainer(),
		NWidget(WWT_RESIZEBOX, Colours::Mauve),
	EndContainer(),
};

/** Window definition for the hotkeys window. */
static WindowDesc _hotkeys_desc(
	WindowPosition::Center, "hotkeys", 460, 360,
	WindowClass::Hotkeys, WindowClass::None,
	{},
	_nested_hotkeys_widgets
);

/** Open the hotkeys window, or bring it to the front. */
void ShowHotkeysWindow()
{
	AllocateWindowDescFront<HotkeysWindow>(_hotkeys_desc, 0);
}

/**
 * Pass a key to the hotkeys window if that is waiting for one.
 * @param keycode The keycode, including modifiers.
 * @param key The character of the key, if any.
 * @return True iff the key must not be handled by anything else.
 */
bool HandleHotkeyCapture(uint keycode, char32_t key)
{
	HotkeysWindow *w = static_cast<HotkeysWindow *>(FindWindowById(WindowClass::Hotkeys, 0));
	return w != nullptr && w->OnCaptureKey(keycode, key);
}
