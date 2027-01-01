/*
 * This file is part of OpenTTD.
 * OpenTTD is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, version 2.
 * OpenTTD is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
 * See the GNU General Public License for more details. You should have received a copy of the GNU General Public License along with OpenTTD. If not, see <https://www.gnu.org/licenses/old-licenses/gpl-2.0>.
 */

/** @file warehouse_widget.h Types related to the warehouse widgets. */

#ifndef WIDGETS_WAREHOUSE_WIDGET_H
#define WIDGETS_WAREHOUSE_WIDGET_H

/** Widgets of the #BuildWarehouseWindow class. */
enum BuildWarehouseWidgets : WidgetID {
	WID_BWH_LOOK_X_FIRST, ///< First of four buildings along the X axis.
	WID_BWH_LOOK_Y_FIRST = WID_BWH_LOOK_X_FIRST + 4, ///< First of four buildings along the Y axis.
	WID_BWH_ROOM = WID_BWH_LOOK_Y_FIRST + 4, ///< Room in each tile.
	WID_BWH_COST, ///< Price of each tile.
};

#endif /* WIDGETS_WAREHOUSE_WIDGET_H */
