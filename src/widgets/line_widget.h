/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file line_widget.h Types related to the line overview widgets. */

#ifndef WIDGETS_LINE_WIDGET_H
#define WIDGETS_LINE_WIDGET_H

/** Widgets of the #LineOverviewWindow class. */
enum LineOverviewWidgets : WidgetID {
	WID_LO_PROBLEMS_ONLY, ///< Toggle to only show lines with a hint.
	WID_LO_SUMMARY, ///< Number of lines and hints.
	WID_LO_SORT_NAME, ///< Sort by name.
	WID_LO_SORT_VEHICLES, ///< Sort by number of vehicles.
	WID_LO_SORT_PROFIT, ///< Sort by profit of the last year.
	WID_LO_SORT_LOAD, ///< Sort by load factor.
	WID_LO_SORT_WAITING, ///< Sort by waiting cargo.
	WID_LO_SORT_HINT, ///< Sort by importance of the hints.
	WID_LO_LIST, ///< List of lines.
	WID_LO_SCROLLBAR, ///< Scrollbar of the list.
	WID_LO_INFO, ///< Details about the selected line.
	WID_LO_LOCATE, ///< Move the main view to the place of the hint.
	WID_LO_VEHICLES, ///< Show the vehicles of the line.
	WID_LO_ORDERS, ///< Show the orders of the line.
	WID_LO_SPACING, ///< Toggle whether the vehicles keep their distance.
	WID_LO_ADD, ///< Add a vehicle to the line.
	WID_LO_REMOVE, ///< Remove a vehicle from the line.
};

#endif /* WIDGETS_LINE_WIDGET_H */
