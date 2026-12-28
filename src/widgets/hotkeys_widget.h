/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file hotkeys_widget.h Types related to the hotkeys widgets. */

#ifndef WIDGETS_HOTKEYS_WIDGET_H
#define WIDGETS_HOTKEYS_WIDGET_H

/** Widgets of the #HotkeysWindow class. */
enum HotkeysWidgets : WidgetID {
	WID_HK_FILTER, ///< Text box for typing a filter string.
	WID_HK_CONFLICTS, ///< Toggle to only show hotkeys with conflicts.
	WID_HK_LIST, ///< List of hotkeys.
	WID_HK_SCROLLBAR, ///< Scrollbar of the list.
	WID_HK_INFO, ///< Details about the selected hotkey.
	WID_HK_CHANGE, ///< Replace the keys of the selected hotkey.
	WID_HK_ADD, ///< Add a key to the selected hotkey.
	WID_HK_CLEAR, ///< Remove the keys of the selected hotkey.
	WID_HK_RESET, ///< Restore the default keys of the selected hotkey.
	WID_HK_RESET_ALL, ///< Restore the default keys of all hotkeys.
};

#endif /* WIDGETS_HOTKEYS_WIDGET_H */
